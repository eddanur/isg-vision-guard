
from ultralytics import YOLO
import cv2

model = YOLO("yolo11n.pt")
results = model("videos/test_saha.jpg")
annotated_frame = results[0].plot()
cv2.imwrite("snapshots/test_sonuc.jpg", annotated_frame)
print("Islem tamam! Sonuc kaydedildi: snapshots/test_sonuc.jpg")