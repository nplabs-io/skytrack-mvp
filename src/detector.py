"""detector.py - YOLO sarmalayicisi (Ch4). Sadece 'person' (COCO sinif 0).
Hedef secimi: onceki hedef varsa ona en yakin kutu, yoksa en yuksek guven."""
import time
import numpy as np
from ultralytics import YOLO


class Detector:
    def __init__(self, model="yolo11n.pt", conf=0.15, imgsz=1280, device=0, cls=0):
        self.model = YOLO(model)
        self.conf, self.imgsz, self.device, self.cls = conf, imgsz, device, cls
        dummy = np.zeros((480, 640, 3), np.uint8)
        for _ in range(3):  # isinma: ilk cagrilar yavas olur, olcume katma
            self.detect(dummy)
        print(f"[det] {model} hazir (device={device}, imgsz={imgsz}, conf={conf})")

    def detect(self, frame, prev=None):
        """frame: BGR. prev: onceki hedefin merkezi (cx, cy) veya None.
        Doner: (hedef, n_kutu, sure_ms). hedef = dict(box, conf, cx, cy) veya None."""
        t0 = time.perf_counter()
        r = self.model.predict(frame, imgsz=self.imgsz, conf=self.conf, classes=self.cls if isinstance(self.cls, list) else [self.cls],
                               device=self.device, verbose=False)[0]
        xyxy = r.boxes.xyxy.cpu().numpy()
        confs = r.boxes.conf.cpu().numpy()
        ms = (time.perf_counter() - t0) * 1000
        if len(xyxy) == 0:
            return None, 0, ms
        cxs = (xyxy[:, 0] + xyxy[:, 2]) / 2
        cys = (xyxy[:, 1] + xyxy[:, 3]) / 2
        if prev is not None:
            i = int(np.argmin((cxs - prev[0]) ** 2 + (cys - prev[1]) ** 2))
        else:
            i = int(np.argmax(confs))
        hedef = dict(box=tuple(int(v) for v in xyxy[i]), conf=float(confs[i]),
                     cx=float(cxs[i]), cy=float(cys[i]))
        return hedef, len(xyxy), ms
