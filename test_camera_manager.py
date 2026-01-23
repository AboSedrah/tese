
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from utils.camera_manager import CameraManager
import time

def test_manager():
    print("Initializing CameraManager...")
    try:
        cm = CameraManager()
        print(f"Available cameras detected: {cm.get_available_cameras()}")
        
        print(f"Attempting to initialize camera {cm.get_available_cameras()[0]}...")
        if cm.initialize_camera(cm.get_available_cameras()[0]):
            print("Camera initialized successfully.")
            
            print("Reading 10 frames...")
            for i in range(10):
                ret, frame = cm.read_frame()
                if ret:
                    print(f"Frame {i}: OK")
                else:
                    print(f"Frame {i}: FAIL")
            
            cm.release()
            print("Camera released.")
        else:
            print("Failed to initialize camera.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_manager()
