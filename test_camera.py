
import cv2
import time

def test_camera():
    print("Testing OpenCV Camera Access...")
    
    available_cameras = []
    
    # Test first 5 indices
    for i in range(5):
        print(f"Checking camera index {i}...")
        cap = cv2.VideoCapture(i)
        
        if cap.isOpened():
            print(f"  [SUCCESS] Camera {i} opened.")
            
            # Try to read a frame
            ret, frame = cap.read()
            if ret:
                print(f"  [SUCCESS] Read frame from camera {i}. Resolution: {frame.shape[1]}x{frame.shape[0]}")
                available_cameras.append(i)
            else:
                print(f"  [FAILURE] Camera {i} opened but failed to read frame.")
                
            cap.release()
        else:
            print(f"  [FAILURE] Could not open camera {i}.")

    print("\nSummary:")
    if available_cameras:
        print(f"Working cameras found at indices: {available_cameras}")
        print("Detailed test for first working camera:")
        
        idx = available_cameras[0]
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            start = time.time()
            frames = 0
            print("Reading 30 frames...")
            while frames < 30:
                ret, frame = cap.read()
                if ret:
                    frames += 1
                else:
                    print("Frame read failed during loop.")
                    break
            end = time.time()
            print(f"Read {frames} frames in {end - start:.2f} seconds.")
            cap.release()
    else:
        print("NO working cameras found.")

if __name__ == "__main__":
    test_camera()
