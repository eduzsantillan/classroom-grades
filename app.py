import csv
import logging
import os
from typing import Any, Callable

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = (
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.student-submissions.me.readonly",
)

CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"
OUTPUT_FILE = "classroom_grades.csv"
TARGET_LABEL = "nota final"
CSV_HEADERS = ("course_id", "course_name", "title", "assigned_grade", "update_time")

logger = logging.getLogger(__name__)


def authenticate() -> Credentials:
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return creds


def paginate(fetch_page: Callable[[str | None], dict[str, Any]], items_key: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token = None

    while True:
        response = fetch_page(page_token)
        items.extend(response.get(items_key, []))
        page_token = response.get("nextPageToken")
        if not page_token:
            return items


def get_all_courses(service: Any) -> list[dict[str, Any]]:
    return paginate(
        lambda page_token: service.courses().list(
            pageSize=100,
            pageToken=page_token,
            courseStates=["ACTIVE"],
        ).execute(),
        items_key="courses",
    )


def get_all_submissions(service: Any, course_id: str) -> list[dict[str, Any]]:
    return paginate(
        lambda page_token: service.courses().courseWork().studentSubmissions().list(
            courseId=course_id,
            courseWorkId="-",
            pageSize=100,
            pageToken=page_token,
        ).execute(),
        items_key="studentSubmissions",
    )


def get_coursework_map(service: Any, course_id: str) -> dict[str, str]:
    coursework_items = paginate(
        lambda page_token: service.courses().courseWork().list(
            courseId=course_id,
            pageSize=100,
            pageToken=page_token,
        ).execute(),
        items_key="courseWork",
    )

    return {cw["id"]: cw.get("title", "") for cw in coursework_items}


def export_to_csv(rows: list[list[str]]) -> None:
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(CSV_HEADERS)
        writer.writerows(rows)


def contains_target_label(title: str) -> bool:
    return TARGET_LABEL.casefold() in title.casefold()


def build_rows_for_course(
    service: Any,
    course: dict[str, Any],
) -> list[list[str]]:
    course_id = str(course.get("id", ""))
    course_name = str(course.get("name", ""))
    logger.info("Procesando curso: %s (%s)", course_name, course_id)

    try:
        coursework_map = get_coursework_map(service, course_id)
    except HttpError as error:
        logger.warning("No se pudo obtener coursework_map: %s", error)
        coursework_map = {}

    try:
        submissions = get_all_submissions(service, course_id)
    except HttpError as error:
        logger.error("Error en curso %s: %s", course_name, error)
        return []

    rows = []
    for submission in submissions:
        coursework_id = str(submission.get("courseWorkId", ""))
        title = coursework_map.get(coursework_id, "")
        if title and contains_target_label(title):
            rows.append(
                [
                    course_id,
                    course_name,
                    title,
                    str(submission.get("assignedGrade", "")),
                    str(submission.get("updateTime", "")),
                ]
            )
    return rows


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(
            f"No se encontró {CREDENTIALS_FILE}. Pon tu archivo OAuth descargado con ese nombre en esta carpeta."
        )

    creds = authenticate()
    service = build("classroom", "v1", credentials=creds)

    logger.info("Obteniendo cursos...")
    courses = get_all_courses(service)

    if not courses:
        logger.info("No se encontraron cursos activos.")
        return

    all_rows = []
    for course in courses:
        all_rows.extend(build_rows_for_course(service, course))

    export_to_csv(all_rows)
    logger.info("Archivo generado: %s", OUTPUT_FILE)


if __name__ == "__main__":
    main()
