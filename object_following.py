import cv2
import numpy as np
import time
from gpiozero import AngularServo, Motor
from tflite_runtime.interpreter import Interpreter

# --- [1. Hardware Setup] ---
# Servo Motor (Steering)
# Using GPIO 17 as per previous discussion to avoid audio conflict
servo = AngularServo(17, min_angle=-90, max_angle=90, min_pulse_width=0.0005, max_pulse_width=0.0024)

# DC Motor (Rear Wheel Drive)
# UPDATED PINS: Forward=21, Backward=26
rear_motor = Motor(forward=21, backward=26)

# --- [2. AI Model Configuration] ---
MODEL_PATH = 'model/detect.tflite'
LABEL_PATH = 'model/labelmap.txt'
TARGET_OBJECT = 'chair'  # Target to follow (must exist in labelmap.txt)
CONFIDENCE_THRESHOLD = 0.3 # Confidence threshold (0.5 = 50%)

# --- [3. Load TFLite Model] ---
print("Loading AI Model...")
with open(LABEL_PATH, 'r') as f:
    labels = [line.strip() for line in f.readlines()]

interpreter = Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
height = input_details[0]['shape'][1]
width = input_details[0]['shape'][2]

# --- [4. Control Variables (PID-like)] ---
STEERING_GAIN = 70.0  # Steering sensitivity
SPEED_GAIN = 0.5      # Speed range (0.0 ~ 1.0)
STOP_AREA_LIMIT = 0.15 # Stop if object area is larger than 15% of screen

def set_steering(angle):
    # Limit steering angle between -90 and 90
    if angle > 90: angle = 90
    if angle < -90: angle = -90
    servo.angle = angle

def drive_motor(speed):
    # Limit speed between 0 and 1
    if speed > 1.0: speed = 1.0
    if speed < 0: speed = 0
    
    if speed == 0:
        rear_motor.stop()
    else:
        rear_motor.forward(speed)

# --- [5. Main Loop] ---
cap = cv2.VideoCapture(0) # Use Camera 0
cap.set(3, 640) # Width
cap.set(4, 480) # Height

print("=== Object Following Started ===")
print(f"Target: {TARGET_OBJECT}")
print("Press 'q' to quit.")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # 1. Preprocess Image
        frame_resized = cv2.resize(frame, (width, height))
        input_data = np.expand_dims(frame_resized, axis=0)
        
        # 2. Run Inference
        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()
        
        # 3. Interpret Results
        boxes = interpreter.get_tensor(output_details[0]['index'])[0] # Bounding boxes
        classes = interpreter.get_tensor(output_details[1]['index'])[0] # Class indices
        scores = interpreter.get_tensor(output_details[2]['index'])[0] # Confidence scores
        
        found_target = False
        target_center_x = 0.0
        target_area = 0.0

        # Loop through detections
        for i in range(len(scores)):
            if ((scores[i] > CONFIDENCE_THRESHOLD) and (scores[i] <= 1.0)):
                object_name = labels[int(classes[i])]
                
                # What AI see
                print(f"I see: {object_name} ({scores[i]*100:.1f}%)")
                
                if object_name == TARGET_OBJECT:
                    # Get box coordinates
                    ymin = int(max(1,(boxes[i][0] * 480)))
                    xmin = int(max(1,(boxes[i][1] * 640)))
                    ymax = int(min(480,(boxes[i][2] * 480)))
                    xmax = int(min(640,(boxes[i][3] * 640)))
                    
                    # Draw rectangle and text on frame
                    cv2.rectangle(frame, (xmin,ymin), (xmax,ymax), (10, 255, 0), 2)
                    cv2.putText(frame, object_name, (xmin, min(ymax, 480-10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)

                    # Calculate Center X and Area
                    cx = (boxes[i][1] + boxes[i][3]) / 2
                    
                    target_center_x = cx
                    target_area = boxes[i][2] - boxes[i][0] # Height ratio of the box
                    
                    found_target = True
                    break # Track only the first detected target

        # 4. Motor Control Logic
        if found_target:
            # [Steering Control]
            # Calculate error from center (0.5)
            error_x = target_center_x - 0.5
            
            # Apply gain and set direction
            # Multiply by -1 if steering is reversed
            steering_angle = error_x * STEERING_GAIN * -1 
            set_steering(steering_angle)
            
            # [Speed Control]
            # Move forward if object is far (small area), stop if close (large area)
            if target_area < STOP_AREA_LIMIT:
                print(f"Target Found! Approaching... (Area: {target_area:.2f})")
                drive_motor(SPEED_GAIN) 
            else:
                print("Target Close enough. Stopping.")
                drive_motor(0) 
                
        else:
            # Target lost
            print("Searching...")
            drive_motor(0) # Stop motor
            set_steering(0) # Center steering
        
        # Display Camera Feed
        cv2.imshow('Object Following', frame)
        
        if cv2.waitKey(1) == ord('q'):
            break

except KeyboardInterrupt:
    print("\nProgram Interrupted by User")

finally:
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    servo.close()
    rear_motor.close()
    print("Resources Released.")
