import unittest
from unittest.mock import MagicMock, patch

from .. import app
from googleapiclient.errors import HttpError



class TestPagination(unittest.TestCase):
    def test_paginate_fetches_all_pages(self) -> None:
        responses = [
            {"courses": [{"id": "1"}], "nextPageToken": "token-1"},
            {"courses": [{"id": "2"}]},
        ]
        mock_fetch = MagicMock(side_effect=responses)

        items = app.paginate(mock_fetch, items_key="courses")

        self.assertEqual(items, [{"id": "1"}, {"id": "2"}])
        self.assertEqual(mock_fetch.call_count, 2)
        mock_fetch.assert_any_call(None)
        mock_fetch.assert_any_call("token-1")


class TestAuthentication(unittest.TestCase):
    @patch("grades.app.Credentials.from_authorized_user_file")
    @patch("os.path.exists")
    def test_authenticate_uses_existing_valid_token(
        self,
        mock_exists,
        mock_from_file: MagicMock,
    ) -> None:
        mock_exists.return_value = True
        valid_creds = MagicMock(valid=True)
        mock_from_file.return_value = valid_creds

        creds = app.authenticate()

        self.assertIs(creds, valid_creds)
        mock_from_file.assert_called_once()

    @patch("grades.app.InstalledAppFlow.from_client_secrets_file")
    @patch("grades.app.Credentials.from_authorized_user_file")
    @patch("os.path.exists")
    def test_authenticate_refreshes_expired_token_when_refresh_token_exists(
        self,
        mock_exists: MagicMock,
        mock_from_file: MagicMock,
        _mock_flow_from_file: MagicMock,
    ) -> None:
        mock_exists.return_value = True
        creds = MagicMock(valid=False, expired=True, refresh_token="token")
        creds.to_json.return_value = "{}"
        mock_from_file.return_value = creds

        result = app.authenticate()

        creds.refresh.assert_called_once()
        self.assertIs(result, creds)

    @patch("grades.app.InstalledAppFlow.from_client_secrets_file")
    @patch("os.path.exists")
    def test_authenticate_runs_oauth_flow_when_token_missing(
        self,
        mock_exists: MagicMock,
        mock_flow_from_file: MagicMock,
    ) -> None:
        mock_exists.return_value = False
        flow = MagicMock()
        flow_creds = MagicMock(valid=True)
        flow_creds.to_json.return_value = "{}"
        flow.run_local_server.return_value = flow_creds
        mock_flow_from_file.return_value = flow

        result = app.authenticate()

        mock_flow_from_file.assert_called_once_with(app.CREDENTIALS_FILE, app.SCOPES)
        flow.run_local_server.assert_called_once_with(port=0)
        self.assertIs(result, flow_creds)


class TestApiWrappers(unittest.TestCase):
    @patch("grades.app.paginate")
    def test_get_all_courses_uses_paginate(self, mock_paginate: MagicMock) -> None:
        expected = [{"id": "c1"}]
        mock_paginate.return_value = expected

        result = app.get_all_courses(service=object())

        self.assertEqual(result, expected)
        mock_paginate.assert_called_once()

    @patch("grades.app.paginate")
    def test_get_all_submissions_uses_paginate(self, mock_paginate: MagicMock) -> None:
        expected = [{"id": "s1"}]
        mock_paginate.return_value = expected

        result = app.get_all_submissions(service=object(), course_id="course-1")

        self.assertEqual(result, expected)
        mock_paginate.assert_called_once()

    @patch("grades.app.paginate")
    def test_get_coursework_map_builds_dict(self, mock_paginate: MagicMock) -> None:
        mock_paginate.return_value = [{"id": "cw-1", "title": "Nota Final"}, {"id": "cw-2"}]

        result = app.get_coursework_map(service=object(), course_id="course-1")

        self.assertEqual(result, {"cw-1": "Nota Final", "cw-2": ""})


class TestHelpers(unittest.TestCase):
    def test_contains_target_label_case_insensitive(self) -> None:
        self.assertTrue(app.contains_target_label("Mi Nota Final del curso"))
        self.assertFalse(app.contains_target_label("Evaluacion parcial"))


class TestCourseRows(unittest.TestCase):
    @patch("grades.app.get_all_submissions")
    @patch("grades.app.get_coursework_map")
    def test_build_rows_for_course_happy_path(
        self,
        mock_coursework_map: MagicMock,
        mock_submissions: MagicMock,
    ) -> None:
        mock_coursework_map.return_value = {"cw-1": "Nota Final"}
        mock_submissions.return_value = [
            {"courseWorkId": "cw-1", "assignedGrade": 18, "updateTime": "2026-04-16T12:00:00Z"},
            {"courseWorkId": "cw-2", "assignedGrade": 15, "updateTime": "2026-04-16T13:00:00Z"},
        ]
        course = {"id": "course-1", "name": "Matematicas"}

        rows = app.build_rows_for_course(service=object(), course=course)

        self.assertEqual(
            rows,
            [["course-1", "Matematicas", "Nota Final", "18", "2026-04-16T12:00:00Z"]],
        )

    @patch("grades.app.get_all_submissions")
    @patch("grades.app.get_coursework_map")
    def test_build_rows_for_course_when_coursework_fails_still_continues(
        self,
        mock_coursework_map: MagicMock,
        mock_submissions: MagicMock,
    ) -> None:
        mock_coursework_map.side_effect = _http_error_403()
        mock_submissions.return_value = [{"courseWorkId": "cw-1", "assignedGrade": 20, "updateTime": "time"}]
        course = {"id": "course-1", "name": "Historia"}

        rows = app.build_rows_for_course(service=object(), course=course)

        self.assertEqual(rows, [])

    @patch("grades.app.get_all_submissions")
    @patch("grades.app.get_coursework_map")
    def test_build_rows_for_course_when_submissions_fails_returns_empty(
        self,
        mock_coursework_map: MagicMock,
        mock_submissions: MagicMock,
    ) -> None:
        mock_coursework_map.return_value = {"cw-1": "Nota Final"}
        mock_submissions.side_effect = _http_error_403()
        course = {"id": "course-1", "name": "Quimica"}

        rows = app.build_rows_for_course(service=object(), course=course)

        self.assertEqual(rows, [])


class TestMainFlow(unittest.TestCase):
    @patch("grades.app.export_to_csv")
    @patch("grades.app.build_rows_for_course")
    @patch("grades.app.get_all_courses")
    @patch("grades.app.build")
    @patch("grades.app.authenticate")
    @patch("os.path.exists")
    def test_main_connects_client_and_exports_happy_path(
        self,
        mock_exists: MagicMock,
        mock_authenticate: MagicMock,
        mock_build: MagicMock,
        mock_get_courses: MagicMock,
        mock_build_rows: MagicMock,
        mock_export: MagicMock,
    ) -> None:
        mock_exists.return_value = True
        fake_creds = object()
        fake_service = object()
        mock_authenticate.return_value = fake_creds
        mock_build.return_value = fake_service
        mock_get_courses.return_value = [{"id": "course-1", "name": "Matematicas"}]
        mock_build_rows.return_value = [["course-1", "Matematicas", "Nota Final", "20", "time"]]

        app.main()

        mock_build.assert_called_once_with("classroom", "v1", credentials=fake_creds)
        mock_export.assert_called_once_with(
            [["course-1", "Matematicas", "Nota Final", "20", "time"]]
        )

    @patch("grades.app.export_to_csv")
    @patch("grades.app.get_all_courses")
    @patch("grades.app.build")
    @patch("grades.app.authenticate")
    @patch("os.path.exists")
    def test_main_when_no_courses_does_not_export(
        self,
        mock_exists: MagicMock,
        mock_authenticate: MagicMock,
        mock_build: MagicMock,
        mock_get_courses: MagicMock,
        mock_export: MagicMock,
    ) -> None:
        mock_exists.return_value = True
        mock_authenticate.return_value = object()
        mock_build.return_value = object()
        mock_get_courses.return_value = []

        app.main()

        mock_export.assert_not_called()

    @patch("os.path.exists", return_value=False)
    def test_main_raises_if_credentials_file_missing(self, _mock_exists: MagicMock) -> None:
        with self.assertRaises(FileNotFoundError):
            app.main()


def _http_error_403() -> HttpError:
    response = MagicMock(status=403, reason="Forbidden")
    return HttpError(resp=response, content=b"forbidden")


if __name__ == "__main__":
    unittest.main()
