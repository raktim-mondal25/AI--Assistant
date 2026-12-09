import struct
import threading
import traceback

import eel
import pyaudio
import pvporcupine


_hotword_detected = threading.Event()
_hotword_command_finished = threading.Event()


def consume_hotword_request():
    if not _hotword_detected.is_set():
        return False
    _hotword_detected.clear()
    return True


def finish_hotword_command():
    _hotword_command_finished.set()


def hotword():
    porcupine = None
    audio_interface = None
    audio_stream = None

    try:
        porcupine = pvporcupine.create(keywords=["computer"])
        audio_interface = pyaudio.PyAudio()
        audio_stream = audio_interface.open(
            rate=porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=porcupine.frame_length,
        )

        print("Listening for hotword...")

        while True:
            pcm = audio_stream.read(
                porcupine.frame_length,
                exception_on_overflow=False,
            )
            pcm = struct.unpack_from("h" * porcupine.frame_length, pcm)
            if porcupine.process(pcm) < 0:
                continue

            print("Hotword detected!")
            audio_stream.stop_stream()
            audio_stream.close()
            audio_stream = None

            _hotword_command_finished.clear()
            _hotword_detected.set()
            _hotword_command_finished.wait()
            _hotword_command_finished.clear()

            audio_stream = audio_interface.open(
                rate=porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=porcupine.frame_length,
            )

    except Exception as error:
        print("Error:", error)
        traceback.print_exc()
    finally:
        if porcupine is not None:
            porcupine.delete()
        if audio_stream is not None:
            audio_stream.close()
        if audio_interface is not None:
            audio_interface.terminate()
