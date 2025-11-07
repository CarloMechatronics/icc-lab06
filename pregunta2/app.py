import os
from datetime import datetime
from urllib.parse import urlparse

from flask import (
    Flask, render_template, request, redirect,
    url_for, send_file, flash
)
import yt_dlp

app = Flask(__name__)
app.secret_key = "dev-only-change-me"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Dominios permitidos (YT/IG/TT)
ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "instagram.com", "www.instagram.com", "l.instagram.com",
    "tiktok.com", "www.tiktok.com", "vm.tiktok.com"
}

def is_supported(url: str) -> bool:
    """Valida que la URL pertenezca a plataformas soportadas."""
    try:
        netloc = urlparse(url).netloc.lower()
        return any(netloc.endswith(h) for h in ALLOWED_HOSTS)
    except Exception:
        return False

def extract_metadata(url: str) -> dict:
    """
    Obtiene metadatos sin descargar el video.
    Retorna 'display_name' (lo que mostraremos) y campos útiles.
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    title = (info.get("title") or "").strip()
    uploader = (info.get("uploader") or "").strip()
    desc = (info.get("description") or "").strip()
    upload_date = info.get("upload_date")  # YYYYMMDD

    # Regla de “nombre” a mostrar
    if title:
        display = title
    elif uploader:
        display = uploader
    elif desc:
        display = (desc[:60] + "…") if len(desc) > 60 else desc
    elif upload_date:
        try:
            display = datetime.strptime(upload_date, "%Y%m%d").strftime("%Y-%m-%d")
        except Exception:
            display = "Video"
    else:
        display = "Video"

    upload_date_iso = None
    if upload_date:
        try:
            upload_date_iso = datetime.strptime(upload_date, "%Y%m%d").strftime("%Y-%m-%d")
        except Exception:
            pass

    return {
        "display_name": display,
        "title": title or None,
        "uploader": uploader or None,
        "description": desc or None,
        "upload_date_iso": upload_date_iso,
        "original_url": info.get("webpage_url") or url
    }

@app.route("/", methods=["GET", "POST"])
def index():
    ctx = {}
    if request.method == "POST":
        url = (request.form.get("video_url") or "").strip()
        ctx["url"] = url  # mantiene el valor en el input

        if not url:
            flash("Por favor, pega una URL.")
        elif not is_supported(url):
            flash("Solo se aceptan URLs de YouTube, Instagram o TikTok.")
        else:
            try:
                ctx["meta"] = extract_metadata(url)
            except Exception as e:
                flash(f"No pude obtener información del enlace: {e}")

    return render_template("index.html", **ctx)

@app.route("/download", methods=["POST"])
def download():
    url = (request.form.get("url") or "").strip()
    if not url or not is_supported(url):
        flash("URL inválida o no soportada.")
        return redirect(url_for("index"))

    outtmpl = os.path.join(DOWNLOAD_DIR, "%(title).200s.%(ext)s")
    ydl_opts = {
        "outtmpl": outtmpl,
        "format": "mp4/bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": True
    }

    filepath = None
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info.get("requested_downloads"):
                filepath = info["requested_downloads"][0].get("filepath")
            else:
                filepath = ydl.prepare_filename(info)
                base, _ = os.path.splitext(filepath)
                if os.path.exists(base + ".mp4"):
                    filepath = base + ".mp4"
    except Exception as e:
        flash(f"Error al descargar: {e}")
        return redirect(url_for("index"))

    if not filepath or not os.path.exists(filepath):
        flash("No se pudo localizar el archivo descargado.")
        return redirect(url_for("index"))

    return send_file(filepath, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
