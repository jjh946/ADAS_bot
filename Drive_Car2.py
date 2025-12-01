import curses
from gpiozero import AngularServo, Motor

# --- [1. Pin Configuration] ---
# Adjust pin numbers according to your actual wiring.
# Servo Motor (Steering)
# Note: min_pulse_width/max_pulse_width might need tuning for your specific servo.
servo = AngularServo(17, min_angle=-90, max_angle=90, min_pulse_width=0.0005, max_pulse_width=0.0024)

# DC Motor (Rear Wheel Drive)
rear_motor = Motor(forward=21, backward=26)

# --- [2. State Variable Initialization] ---
# These variables maintain the current state of the car.
current_speed = 0.0   # Range: -1.0 (Backward) ~ 0.0 (Stop) ~ 1.0 (Forward)
current_angle = 0.0   # Range: -90 (Left) ~ 0 (Center) ~ 90 (Right)

def main(stdscr):
    global current_speed, current_angle
    
    # Curses setup (Hide cursor, non-blocking input)
    curses.curs_set(0)
    stdscr.nodelay(True)  # IMPORTANT: The loop continues even if no key is pressed.
    stdscr.clear()
    
    # Display UI instructions
    stdscr.addstr(0, 0, "=== RC Car Real-time Control ===")
    stdscr.addstr(1, 0, "  [W]: Speed Up / Forward")
    stdscr.addstr(2, 0, "  [S]: Speed Down / Backward")
    stdscr.addstr(3, 0, "  [A]: Turn Left")
    stdscr.addstr(4, 0, "  [D]: Turn Right")
    stdscr.addstr(5, 0, "  [SPACE]: Emergency Stop")
    stdscr.addstr(6, 0, "  [Q]: Quit Program")

    while True:
        # Get keyboard input
        key = stdscr.getch()
        
        # Update state only if a key is pressed
        if key != -1:
            
            # --- [Steering Control (A/D)] ---
            # Updates the angle independent of the motor speed.
            if key == ord('a') or key == ord('A'):
                current_angle -= 10
                if current_angle < -90: current_angle = -90
                
            elif key == ord('d') or key == ord('D'):
                current_angle += 10
                if current_angle > 90: current_angle = 90
            
            # --- [Speed Control (W/S)] ---
            # Updates the speed independent of the steering angle.
            elif key == ord('w') or key == ord('W'):
                current_speed += 0.1
                if current_speed > 1.0: current_speed = 1.0
                
            elif key == ord('s') or key == ord('S'):
                current_speed -= 0.1
                if current_speed < -1.0: current_speed = -1.0

            # --- [Stop & Quit] ---
            elif key == ord(' '): # Spacebar
                current_speed = 0.0
                current_angle = 0.0
            
            elif key == ord('q') or key == ord('Q'):
                break

        # --- [3. Apply Commands to Hardware] ---
        # This block runs continuously, keeping the hardware state 
        # consistent with the variables 'current_speed' and 'current_angle'.
        
        # 1. Apply Steering Angle
        servo.angle = current_angle
        
        # 2. Apply Motor Speed
        if current_speed > 0:
            rear_motor.forward(current_speed)
        elif current_speed < 0:
            rear_motor.backward(abs(current_speed))
        else:
            rear_motor.stop()

        # Update Status Display
        status_msg = f"Status -> Speed: {current_speed:.1f} | Angle: {current_angle}   "
        stdscr.addstr(8, 0, status_msg)
        stdscr.refresh()

# Wrapper to safely initialize and cleanup curses environment
try:
    curses.wrapper(main)
except KeyboardInterrupt:
    pass
finally:
    # Cleanup resources on exit
    servo.close()
    rear_motor.close()
    print("Program Ended.")
