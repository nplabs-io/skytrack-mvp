"""camera.py - Gazebo kamerasini gz-transport ile Python'a alir (D-006).
Gelen kare gz-transport'un KENDI is parcaciginda (thread) islenir,
ana dongu sadece latest() ile en son kareyi okur. Arada kilit (lock) var.
"""
import threading
import time

import cv2
import numpy as np
from gz.msgs10.image_pb2 import Image
from gz.transport13 import Node

TOPIC = ("/world/iris_runway/model/iris_with_gimbal/model/gimbal/"
         "link/pitch_link/sensor/camera/image")

# gz.msgs.PixelFormatType -> BGR'ye cevirme kodu
RGB_INT8, BGR_INT8 = 3, 8
FORMATS = {RGB_INT8: cv2.COLOR_RGB2BGR, BGR_INT8: None}


class Camera:
    def __init__(self, topic=TOPIC):
        self.topic = topic
        self._lock = threading.Lock()
        self._frame = None      # BGR numpy dizisi (yukseklik, genislik, 3)
        self._stamp = None      # sim zamani (sn), mesaj basligindan
        self._wall = None       # karenin geldigi duvar saati (time.monotonic)
        self.count = 0          # gelen toplam kare
        self.info = None        # ilk karenin bilgisi (genislik, step vb.)
        self._node = Node()
        if not self._node.subscribe(Image, topic, self._on_image):
            raise RuntimeError(f"abone olunamadi: {topic}")

    # gz-transport is parcaciginda calisir: kisa tut, ekrana cizim yapma
    def _on_image(self, msg):
        wall = time.monotonic()
        w, h, step = msg.width, msg.height, msg.step
        fmt = msg.pixel_format_type
        if self.info is None:
            self.info = dict(width=w, height=h, step=step, format=fmt,
                             step_ok=(w * 3 == step))
            print(f"[camera] ilk kare: {w}x{h} step={step} "
                  f"(w*3={w*3}, esit={w*3 == step}) format={fmt}")
        if fmt not in FORMATS:
            print(f"[camera] bilinmeyen piksel formati: {fmt}")
            return
        buf = np.frombuffer(msg.data, dtype=np.uint8)
        # her satir 'step' bayt; sondaki dolgu (padding) baytlarini at
        img = buf.reshape(h, step)[:, : w * 3].reshape(h, w, 3)
        code = FORMATS[fmt]
        img = cv2.cvtColor(img, code) if code is not None else img.copy()
        stamp = msg.header.stamp.sec + msg.header.stamp.nsec * 1e-9
        with self._lock:
            self._frame, self._stamp, self._wall = img, stamp, wall
            self.count += 1

    def latest(self):
        """(kare, sim_stamp, duvar_zamani, sayac). Kare yoksa kare=None."""
        with self._lock:
            return self._frame, self._stamp, self._wall, self.count
