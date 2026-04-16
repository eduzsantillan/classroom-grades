# 📊 Google Classroom Grades Exporter

Script en Python para exportar tus notas desde Google Classroom a un CSV.

---

## 🧠 Requisitos

* Python 3.8+
* Cuenta Google con acceso a Classroom

---

## 📦 Instalación

```bash
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib
pip install pytest coverage
```

---

## 🔐 Configuración en Google Cloud (PASO A PASO)

### 1. Crear proyecto

1. Ve a: https://console.cloud.google.com/
2. Arriba selecciona proyecto → **New Project**
3. Ponle nombre (ej: `classroom-export`)
4. Click en **Create**

---

### 2. Habilitar Google Classroom API

1. Ve a **APIs & Services → Library**
2. Busca: `Google Classroom API`
3. Click en **Enable**

---

### 3. Configurar OAuth Consent Screen

1. Ve a **APIs & Services → OAuth consent screen**

2. Selecciona:
   👉 **User Type: Internal** ✅ *(IMPORTANTE)*

* Usa esto si solo tú usarás el script
* No requiere verificación

3. Completa:

* App name → `Classroom Export`
* User support email → tu correo
* Developer contact → tu correo

4. Click en **Save and Continue** (todo default)

---

### 4. Crear credenciales OAuth

1. Ve a **APIs & Services → Credentials**

2. Click en **Create Credentials → OAuth Client ID**

3. Tipo de aplicación:
   👉 **Desktop App** ✅

4. Nombre: `local-script`

5. Click en **Create**

---

### 5. Descargar credenciales

1. Click en **Download JSON**
2. Renombra el archivo a:

```bash
credentials.json
```

3. Colócalo en la raíz del proyecto

---

## ▶️ Ejecución

```bash
python app.py
```

---

### 🔐 Primera ejecución

* Se abrirá el navegador automáticamente
* Inicia sesión con tu cuenta Google
* Acepta permisos

Se generará:

```bash
classroom_grades.csv
```

---

## ⚠️ Notas importantes

* Este script usa permisos de solo lectura
* Solo accede a tus cursos
* Se generará un archivo `token.json` después del login

---

## 🧪 Si falla algo

### Resetear autenticación:

```bash
rm token.json
python app.py
```

---

## ✅ Tests y cobertura

### Ejecutar tests unitarios

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

### Ejecutar con `pytest`

```bash
python3 -m pytest -q
```

### Reporte de cobertura

```bash
python3 -m coverage run -m pytest -q
python3 -m coverage report -m
```

Actualmente la cobertura total del proyecto es ~97%.
