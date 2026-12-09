import multiprocessing
import subprocess

# Start Friday in a separate process so device.bat can run during startup.
def startFriday():
    print("Process 1 is running...")
    from main import start
    start()


if __name__=='__main__':
    p1 = multiprocessing.Process(target=startFriday)
    p1.start()
    subprocess.call([r'device.bat'])
    p1.join()
    print("System stop")