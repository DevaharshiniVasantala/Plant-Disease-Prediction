import os
import io
import json
import base64
from functools import wraps

import numpy as np
from PIL import Image, UnidentifiedImageError
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash
)
from tensorflow.keras.models import load_model

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit

# ---- Login credentials (change these, or set environment variables) ----
USERNAME = os.environ.get("APP_USERNAME", "admin")
PASSWORD = os.environ.get("APP_PASSWORD", "plant123")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

# ---- Load model and class labels once at startup ----
model = load_model(os.path.join(BASE_DIR, "plant_disease_model.h5"))

with open(os.path.join(BASE_DIR, "class_indices.json"), "r") as f:
    class_indices = {int(k): v for k, v in json.load(f).items()}

# Use the input size the model was actually trained with (falls back to 224)
try:
    shape = model.input_shape
    if isinstance(shape, list):
        shape = shape[0]
    IMG_H, IMG_W = int(shape[1]), int(shape[2])
except Exception:
    IMG_H, IMG_W = 224, 224


# ---------------------------------------------------------------- helpers
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def preprocess_image(image):
    """Convert any image (RGB, RGBA, grayscale, palette) to a model-ready batch."""
    image = image.convert("RGB")
    image = image.resize((IMG_W, IMG_H))
    arr = np.array(image, dtype="float32") / 255.0
    return np.expand_dims(arr, axis=0)


def pretty_label(raw):
    """'Tomato___Late_blight' -> ('Tomato', 'Late blight', is_healthy)"""
    if "___" in raw:
        crop, condition = raw.split("___", 1)
    else:
        crop, condition = "Plant", raw
    crop = crop.replace("_", " ").strip()
    condition = condition.replace("_", " ").strip()
    return crop, condition, condition.lower() == "healthy"


def image_to_data_uri(image):
    thumb = image.convert("RGB")
    thumb.thumbnail((700, 700))
    buf = io.BytesIO()
    thumb.save(buf, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


# ----------------------------------------------------------------- routes
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == USERNAME and password == PASSWORD:
            session["logged_in"] = True
            session["user"] = username
            return redirect(url_for("index"))
        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    result = None

    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            flash("Please choose an image first.", "error")
        elif not allowed_file(file.filename):
            flash("Unsupported file type. Use JPG, PNG or WEBP.", "error")
        else:
            try:
                image = Image.open(file.stream)
                image.load()
                batch = preprocess_image(image)

                preds = model.predict(batch, verbose=0)[0]
                top_idx = np.argsort(preds)[::-1][:3]

                best = int(top_idx[0])
                crop, condition, healthy = pretty_label(class_indices[best])

                result = {
                    "crop": crop,
                    "condition": condition,
                    "healthy": healthy,
                    "confidence": round(float(preds[best]) * 100, 2),
                    "image": image_to_data_uri(image),
                    "top3": [
                        {
                            "name": " — ".join(pretty_label(class_indices[int(i)])[:2]),
                            "confidence": round(float(preds[int(i)]) * 100, 2),
                        }
                        for i in top_idx
                    ],
                }
            except UnidentifiedImageError:
                flash("That file doesn't look like a valid image.", "error")
            except Exception as exc:  # show the real problem instead of failing silently
                app.logger.exception("Prediction failed")
                flash(f"Prediction failed: {exc}", "error")

    return render_template("index.html", result=result, user=session.get("user"))


@app.errorhandler(413)
def too_large(_):
    flash("File too large. Maximum size is 10 MB.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True,port = 5001)
