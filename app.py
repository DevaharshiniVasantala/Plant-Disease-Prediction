from flask import Flask, render_template, request
import numpy as np
from PIL import Image
import json
from tensorflow.keras.models import load_model

app = Flask(__name__)

# Load trained model
model = load_model('plant_disease_model.h5')

# Load class labels
with open('class_indices.json', 'r') as f:
    class_indices = json.load(f)

# Convert keys to int
class_indices = {int(k): v for k, v in class_indices.items()}

# Image preprocessing
def preprocess_image(image):
    image = image.resize((224, 224))
    image = np.array(image)

    # Handle grayscale images
    if image.shape[-1] == 4:
        image = image[:, :, :3]

    image = np.expand_dims(image, axis=0)
    image = image / 255.0
    return image

@app.route('/', methods=['GET', 'POST'])
def index():
    prediction = None
    confidence = None

    if request.method == 'POST':
        file = request.files['file']

        if file:
            image = Image.open(file)
            processed = preprocess_image(image)

            pred = model.predict(processed)

            predicted_class = class_indices[np.argmax(pred)]
            confidence = round(np.max(pred) * 100, 2)

            prediction = predicted_class

    return render_template('index.html', prediction=prediction, confidence=confidence)

if __name__ == '__main__':
    app.run(debug=True)