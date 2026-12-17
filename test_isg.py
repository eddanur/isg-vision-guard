from ultralytics import YOLO
import cv2

model = YOLO("models/best.pt")
results = model("videos/test_saha.jpg", conf=0.25)

print("Tespit edilenler:")
for box in results[0].boxes:
    sinif = model.names[int(box.cls)]
    guven = float(box.conf)
    print(f"- {sinif}: {guven:.2f}")

annotated_frame = results[0].plot()
cv2.imwrite("snapshots/isg_sonuc.jpg", annotated_frame)
print("Kaydedildi: snapshots/isg_sonuc.jpg")