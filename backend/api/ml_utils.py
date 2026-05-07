import joblib
import os
from django.conf import settings

# The complaint_model.joblib is a FULL PIPELINE (vectorizer + classifier in one).
# We should load just this ONE file — not the vectorizer separately.
MODEL_PATH = os.path.join(settings.BASE_DIR, 'ml_models', 'complaint_model.joblib')

_pipeline = None

def load_model():
    global _pipeline
    if _pipeline is None:
        if os.path.exists(MODEL_PATH):
            try:
                _pipeline = joblib.load(MODEL_PATH)
                print("✅ AI SUCCESS: Full complaint classification pipeline loaded.")
            except Exception as e:
                print(f"❌ AI ERROR: Could not load pipeline: {e}")
        else:
            print(f"⚠️ AI WARNING: Model file not found at: {MODEL_PATH}")
            print("   Make sure 'complaint_model.joblib' is inside 'backend/ml_models/'")

def predict_complaint_category(text):
    """
    Takes raw complaint text and returns the predicted category string.
    The pipeline handles vectorization + classification automatically.
    """
    load_model()

    if not text or len(text.strip()) < 3:
        print("⚠️ AI DEBUG: Text too short, defaulting to OTHER.")
        return 'OTHER'

    if _pipeline:
        try:
            # The pipeline handles BOTH vectorization and prediction internally.
            # We just pass the raw text directly.
            prediction = _pipeline.predict([text])[0]

            # Normalize to UPPERCASE to match Django model choices
            final_result = str(prediction).strip().upper()

            print(f"🤖 AI DEBUG: '{text[:40]}...' → Predicted: {final_result}")
            return final_result
        except Exception as e:
            print(f"❌ AI PREDICTION ERROR: {e}")
            return 'OTHER'

    print("⚠️ AI: Pipeline not loaded, returning OTHER.")
    return 'OTHER'
