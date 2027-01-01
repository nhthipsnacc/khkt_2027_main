# Đóng gói ảnh PNG thành DICOM mô phỏng để thử thao tác đổi cửa sổ hiển thị.
"""Tạo DICOM minh họa từ PNG. Các thông số mô phỏng không dùng để đo lâm sàng."""
import os
import cv2
import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PNG = os.path.join(BASE_DIR, "du_lieu", "ca_mau", "case_02_cardiomegaly.png")
DST_DCM = os.path.join(BASE_DIR, "du_lieu", "ca_mau", "sample_cardiomegaly_PA.dcm")


# Đóng gói ảnh PNG thành DICOM mô phỏng để thử thao tác đổi cửa sổ hiển thị.
def main():
    if not os.path.exists(SRC_PNG):
        print("Không tìm thấy ảnh nguồn:", SRC_PNG)
        return
    gray = cv2.imread(SRC_PNG, cv2.IMREAD_GRAYSCALE)
    h, w = gray.shape[:2]

    # Chuyển sang 12-bit MONOCHROME1 (đảo ngược cường độ như nhiều máy X-quang bệnh viện)
    arr_12 = ((255 - gray).astype(np.uint16)) * 16

    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = pydicom.uid.DigitalXRayImageStorageForPresentation
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset(DST_DCM, {}, file_meta=file_meta, preamble=b"\0" * 128)
    # Không đưa tên hoặc mã người bệnh vào tệp minh họa.
    ds.Modality = "DX"
    ds.BodyPartExamined = "CHEST"
    ds.ViewPosition = "PA"
    ds.PhotometricInterpretation = "MONOCHROME1"
    # Giả định bề ngang 350 mm để minh họa thước đo, không phải số đo gốc.
    px_mm = round(350.0 / float(max(w, 1)), 4)
    ds.PixelSpacing = [px_mm, px_mm]
    ds.ImagerPixelSpacing = [px_mm, px_mm]
    ds.SamplesPerPixel = 1
    ds.Rows = h
    ds.Columns = w
    ds.BitsAllocated = 16
    ds.BitsStored = 12
    ds.HighBit = 11
    ds.PixelRepresentation = 0
    ds.WindowCenter = 2048
    ds.WindowWidth = 4096
    ds.PixelData = arr_12.tobytes()
    ds.save_as(DST_DCM, enforce_file_format=True)
    print(f"[DICOM Demo] Đã tạo tệp DICOM mô phỏng MONOCHROME1 + PixelSpacing={px_mm} mm/px tại: {DST_DCM}")


if __name__ == "__main__":
    main()

