"""Model setup helper for FaceID.

Run this script before first launch to download and verify the DeepFace ArcFace
model weights, reducing the startup delay when the desktop app opens.
"""

from deepface import DeepFace
import os


def download_weights():
    """Download and verify the ArcFace model weights used by FaceID.

    Args:
        None.

    Returns:
        None.
    """
    print("------------------------------------------------")
    print("FaceID Setup: Downloading AI Models")
    print("------------------------------------------------")
    print("Initializing ArcFace... (This will trigger the download)")

    try:
        # This function builds the model architecture and loads weights.
        # If weights are missing, DeepFace downloads them automatically here.
        DeepFace.build_model("ArcFace")
        print("\n[SUCCESS] ArcFace model downloaded and verified.")
        print("You can now run 'main.py' and the app will start instantly.")

    except Exception as e:
        print(f"\n[ERROR] Failed to download model: {e}")
        print("Please check your internet connection.")


if __name__ == "__main__":
    download_weights()
