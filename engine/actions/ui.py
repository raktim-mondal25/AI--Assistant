from playsound import playsound

import eel


@eel.expose
def play_assistant_sound():
    music_dir = "www\\assests\\audio\\notification-sound-effect-372475.mp3"
    playsound(music_dir)
