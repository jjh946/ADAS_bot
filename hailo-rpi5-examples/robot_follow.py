import sys
import threading
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib
import os
import argparse
import multiprocessing
import numpy as np
import setproctitle
import cv2
import time
import hailo
from gpiozero import AngularServo, Motor

# --- [1. Motor Hardware Setup] ---
servo = AngularServo(17, min_angle=-90, max_angle=90, min_pulse_width=0.0005, max_pulse_width=0.0024)
rear_motor = Motor(forward=21, backward=26)

# --- [2. Control Variables Setup] ---
STEERING_GAIN = 160.0
STOP_AREA_LIMIT = 0.40
MOTOR_SPEED = 0.5

def control_robot(target_x, target_area):
    # 1. Steering Controlf
    error_x = target_x - 0.5
    steering_angle = error_x * STEERING_GAIN
    
    if steering_angle > 180: steering_angle = 180
    if steering_angle < -180: steering_angle = -180
    
    servo.angle = steering_angle
    
    # 2. Motor Speed Control
    if target_area > 0 and target_area < STOP_AREA_LIMIT:
        rear_motor.forward(MOTOR_SPEED)
        # [DEBUG] Print Go status
        print(f"[GO] Area: {target_area:.4f} | Angle: {steering_angle:.1f}")
    else:
        rear_motor.stop()
        # [DEBUG] Print Stop reason
        if target_area >= STOP_AREA_LIMIT:
            print(f"[STOP] Too Close! Area: {target_area:.4f}")
        else:
            # print(f"[WAIT] Target Lost...")
            pass

# --------------------------------------------------------------------------------
# GStreamer Callback Function
# --------------------------------------------------------------------------------
def app_callback(pad, info, user_data):
    buffer = info.get_buffer()
    if buffer is None:
        return Gst.PadProbeReturn.OK

    roi = hailo.get_roi_from_buffer(buffer)
    detections = roi.get_objects_typed(hailo.HAILO_DETECTION)

    found_person = False
    
    for detection in detections:
        label = detection.get_label()
        
        # Check for 'person'
        if label == "person":
            bbox = detection.get_bbox()
            
            center_x = (bbox.xmin() + bbox.xmax()) / 2
            area = (bbox.ymax() - bbox.ymin()) * (bbox.xmax() - bbox.xmin())
            
            control_robot(center_x, area)
            
            found_person = True
            break 

    if not found_person:
        rear_motor.stop()
        servo.angle = 0

    return Gst.PadProbeReturn.OK

# --------------------------------------------------------------------------------
# Main Pipeline Setup
# --------------------------------------------------------------------------------
def get_pipeline_string(hef_path):
    # Source -> Resize -> AI Model -> Post Process -> Display
    source_element = (
        "libcamerasrc ! video/x-raw, format=RGB, width=640, height=480 ! "
        "videoconvert ! "
        "videoscale ! video/x-raw, format=RGB, width=640, height=640"
    )
    
    post_process_so = "/usr/local/hailo/resources/so/libyolo_hailortpp_postprocess.so"
    
    pipeline_string = (
        f'{source_element} ! '
        f'queue name=inference_input_q max-size-buffers=3 ! '
        f'hailonet hef-path={hef_path} batch-size=1 ! '
        f'queue name=inference_output_q max-size-buffers=3 ! '
        f'hailofilter so-path={post_process_so} function-name=filter_letterbox qos=false ! '
        f'queue name=display_input_q max-size-buffers=3 ! ' # <--- We will attach probe here!
        f'hailooverlay ! '
        f'videoconvert ! '
        f'fpsdisplaysink video-sink=autovideosink name=hailo_display sync=false text-overlay=false'
    )
    return pipeline_string

def main():
    hef_path = "/usr/local/hailo/resources/models/hailo8/yolov8m.hef"
    
    Gst.init(None)
    pipeline_string = get_pipeline_string(hef_path)
    
    print("Initializing Robot & AI...")
    try:
        pipeline = Gst.parse_launch(pipeline_string)
    except Exception as e:
        print(e)
        sys.exit(1)

    # [FIX IS HERE]
    # Changed from 'inference_output_q' to 'display_input_q'
    # We must read data AFTER 'hailofilter' has processed it.
    hailo_filter = pipeline.get_by_name("display_input_q")
    hailo_filter_pad = hailo_filter.get_static_pad("src")
    hailo_filter_pad.add_probe(Gst.PadProbeType.BUFFER, app_callback, None)

    loop = GLib.MainLoop()
    pipeline.set_state(Gst.State.PLAYING)
    print("=== Robot Started! Press Ctrl+C to Stop ===")

    try:
        loop.run()
    except KeyboardInterrupt:
        pass
    finally:
        print("\nStopping...")
        pipeline.set_state(Gst.State.NULL)
        rear_motor.close()
        servo.close()

if __name__ == '__main__':
    main()
