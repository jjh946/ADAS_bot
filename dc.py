from gpiozero import Motor
from time import sleep

motor = Motor(forward=21, backward=26, enable=4, pwm=True)

print("DC Motor Control... Press Ctrl+C to exit")

try:
    while True:
        print("Forward")
        motor.forward(speed=1.0)
        sleep(2)

        print("Stop")
        motor.stop()
        sleep(1)

        print("Backward")
        motor.backward(speed=1.0)
        sleep(2)

        print("Stop")
        motor.stop()
        sleep(1)

except KeyboardInterrupt:
    print("Stopping...")
    motor.close()
