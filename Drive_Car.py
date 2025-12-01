from gpiozero import AngularServo, Motor
from time import sleep

# --- [Pin Configuration] ---
# Servo Motor setup 
# (Check your servo's pulse width specs. Usually 0.0005~0.0024 works for SG90/MG996R)
servo = AngularServo(18, min_angle=-90, max_angle=90, min_pulse_width=0.0005, max_pulse_width=0.0024)

# DC Motor (Rear wheels) setup
# Adjust 'forward' and 'backward' pin numbers based on your wiring
rear_motor = Motor(forward=21, backward=26)

# --- [Control Functions] ---

def go_straight(speed=0.5):
    """
    speed: value between 0.0 and 1.0
    """
    print(f"Forward: Speed {speed}")
    rear_motor.forward(speed)

def go_backward(speed=0.5):
    print(f"Backward: Speed {speed}")
    rear_motor.backward(speed)

def stop_car():
    print("Stopping")
    rear_motor.stop()

def set_steering(angle):
    """
    angle: -90 (Full Left) ~ 0 (Center) ~ 90 (Full Right)
    """
    # Safety limit for servo angles
    if angle > 90: angle = 90
    if angle < -90: angle = -90
    
    print(f"Steering Angle: {angle}")
    servo.angle = angle

# --- [Main Test Loop] ---
print("=== RC Car Control Started ===")
print("Commands: w(Forward), s(Backward), a(Left), d(Right), q(Stop/Center), x(Exit)")

try:
    while True:
        # Get user input
        cmd = input("Enter command: ").strip().lower()
        
        if cmd == 'w':
            go_straight(0.6)  # Forward at 60% speed
        elif cmd == 's':
            go_backward(0.6)  # Backward at 60% speed
        elif cmd == 'a':
            set_steering(-170) # Turn Left 45 degrees
        elif cmd == 'd':
            set_steering(180)  # Turn Right 45 degrees
        elif cmd == 'q':
            stop_car()
            set_steering(0)   # Center wheels
        elif cmd == 'x':
            print("Exiting Program")
            break
        else:
            stop_car() # Stop if unknown command

except KeyboardInterrupt:
    print("\nForced Exit (Ctrl+C detected)")
    
finally:
    # Cleanup resources
    servo.close()
    rear_motor.close()
