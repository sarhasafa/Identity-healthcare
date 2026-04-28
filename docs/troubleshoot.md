# Ayurvedic Installation Troubleshooting Guide

If you encounter errors while running `pip install -r requirements.txt`, please follow these steps:

## 1. Ensure Python Version
The project is optimized for **Python 3.10 or 3.11**. 
- If using **Python 3.12**, some dependencies (like `eventlet`) may require the latest versions.
- Check your version: `python --version`

## 2. Upgrade Pip & Setuptools
Often, installation failures are due to outdated package managers.
```bash
python -m pip install --upgrade pip setuptools wheel
```

## 3. Common Errors & Fixes

### Error: "AttributeError: module 'ssl' has no attribute 'wrap_socket'"
**Cause**: Python 3.12 and 3.13 removed legacy SSL functions that `eventlet` depends on.
**Fix**: 
- We have updated `app.py` to automatically detect Python 3.12+ and switch to `threading` mode.
- Uninstall the broken driver:
  ```bash
  pip uninstall eventlet gevent
  ```
- The application will now run correctly using the standard Python threading library.

## 4. Last Resort: Minimal Installation
If the above fails, you can install the core framework only to get the system running (without advanced security headers or async telemetry):
```bash
pip install flask flask-sqlalchemy flask-login flask-wtf authlib pyotp qrcode python-dotenv requests
```

## 5. Execution Tip
Always use a **Virtual Environment** to avoid conflicts with other projects:
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```
