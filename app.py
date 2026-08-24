"""NetSage AI: Web Application & Vercel Entrypoint.

Exposes ASGI `app` and `handler` for Vercel Python Runtime and WSGI/ASGI servers.
For Streamlit dashboard: run `streamlit run streamlit_app.py`
"""

from api.index import app, handler

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
