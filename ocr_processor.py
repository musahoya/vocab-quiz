"""
영수증 이미지에서 텍스트를 추출하는 OCR 처리 모듈
EasyOCR을 사용하여 한글 영수증 인식 최적화
"""

import os
import logging
from typing import List, Optional
from pathlib import Path

try:
    import easyocr
    import cv2
    import numpy as np
    from PIL import Image
except ImportError as e:
    print(f"필수 라이브러리가 설치되지 않았습니다: {e}")
    print("pip install -r requirements.txt 를 실행하세요.")
    raise

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('receipt_ocr.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class OCRProcessor:
    """영수증 이미지 OCR 처리 클래스"""

    def __init__(self, languages: List[str] = ['ko', 'en'], gpu: bool = False):
        """
        OCR 프로세서 초기화

        Args:
            languages: 인식할 언어 리스트 (기본값: 한글, 영어)
            gpu: GPU 사용 여부 (기본값: False)
        """
        logger.info(f"OCR 프로세서 초기화 중... (언어: {languages}, GPU: {gpu})")
        try:
            self.reader = easyocr.Reader(languages, gpu=gpu)
            logger.info("OCR 프로세서 초기화 완료")
        except Exception as e:
            logger.error(f"OCR 프로세서 초기화 실패: {e}")
            raise

    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        이미지 전처리 (OCR 정확도 향상을 위해)

        Args:
            image_path: 이미지 파일 경로

        Returns:
            전처리된 이미지 (numpy array)
        """
        try:
            # 이미지 읽기
            img = cv2.imread(image_path)

            if img is None:
                raise ValueError(f"이미지를 읽을 수 없습니다: {image_path}")

            # 그레이스케일 변환
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # 노이즈 제거
            denoised = cv2.fastNlMeansDenoising(gray)

            # 대비 향상 (CLAHE - Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(denoised)

            # 이진화 (Adaptive Thresholding)
            binary = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )

            logger.debug(f"이미지 전처리 완료: {image_path}")
            return binary

        except Exception as e:
            logger.error(f"이미지 전처리 실패: {image_path} - {e}")
            # 전처리 실패 시 원본 이미지 사용
            return cv2.imread(image_path)

    def extract_text(self, image_path: str, preprocess: bool = True) -> str:
        """
        이미지에서 텍스트 추출

        Args:
            image_path: 이미지 파일 경로
            preprocess: 전처리 사용 여부

        Returns:
            추출된 텍스트 (문자열)
        """
        try:
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"파일을 찾을 수 없습니다: {image_path}")

            logger.info(f"텍스트 추출 시작: {image_path}")

            # 이미지 전처리
            if preprocess:
                img = self.preprocess_image(image_path)
            else:
                img = image_path

            # OCR 수행
            results = self.reader.readtext(img, detail=0)

            # 결과를 줄바꿈으로 연결
            text = '\n'.join(results)

            logger.info(f"텍스트 추출 완료: {len(text)} 글자")
            logger.debug(f"추출된 텍스트:\n{text}")

            return text

        except Exception as e:
            logger.error(f"텍스트 추출 실패: {image_path} - {e}")
            return ""

    def extract_text_with_positions(self, image_path: str, preprocess: bool = True) -> List[dict]:
        """
        이미지에서 텍스트와 위치 정보를 함께 추출

        Args:
            image_path: 이미지 파일 경로
            preprocess: 전처리 사용 여부

        Returns:
            텍스트와 위치 정보가 담긴 딕셔너리 리스트
            [{'text': '텍스트', 'confidence': 0.95, 'bbox': [[x1,y1], [x2,y2], ...]}, ...]
        """
        try:
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"파일을 찾을 수 없습니다: {image_path}")

            logger.info(f"텍스트 및 위치 추출 시작: {image_path}")

            # 이미지 전처리
            if preprocess:
                img = self.preprocess_image(image_path)
            else:
                img = image_path

            # OCR 수행 (상세 정보 포함)
            results = self.reader.readtext(img)

            # 결과 정리
            extracted_data = []
            for (bbox, text, confidence) in results:
                extracted_data.append({
                    'text': text,
                    'confidence': confidence,
                    'bbox': bbox
                })

            logger.info(f"텍스트 추출 완료: {len(extracted_data)}개 항목")

            return extracted_data

        except Exception as e:
            logger.error(f"텍스트 추출 실패: {image_path} - {e}")
            return []

    def batch_extract(self, folder_path: str,
                     extensions: List[str] = ['.jpg', '.jpeg', '.png'],
                     preprocess: bool = True) -> dict:
        """
        폴더 내 모든 이미지에서 텍스트 일괄 추출

        Args:
            folder_path: 이미지 폴더 경로
            extensions: 처리할 이미지 확장자 리스트
            preprocess: 전처리 사용 여부

        Returns:
            {파일명: 추출된 텍스트} 딕셔너리
        """
        results = {}

        if not os.path.exists(folder_path):
            logger.error(f"폴더를 찾을 수 없습니다: {folder_path}")
            return results

        # 이미지 파일 찾기
        image_files = []
        for ext in extensions:
            image_files.extend(Path(folder_path).glob(f'*{ext}'))
            image_files.extend(Path(folder_path).glob(f'*{ext.upper()}'))

        logger.info(f"총 {len(image_files)}개 이미지 파일 발견")

        # 각 이미지에서 텍스트 추출
        for i, image_file in enumerate(image_files, 1):
            logger.info(f"처리 중 ({i}/{len(image_files)}): {image_file.name}")
            text = self.extract_text(str(image_file), preprocess=preprocess)
            results[image_file.name] = text

        logger.info(f"일괄 추출 완료: {len(results)}개 파일")
        return results


# 테스트 코드
if __name__ == "__main__":
    print("=" * 50)
    print("OCR 프로세서 테스트")
    print("=" * 50)

    # OCR 프로세서 초기화
    processor = OCRProcessor(languages=['ko', 'en'], gpu=False)

    # receipts 폴더에서 테스트
    receipts_folder = "./receipts"

    if os.path.exists(receipts_folder):
        # 일괄 추출 테스트
        results = processor.batch_extract(receipts_folder)

        if results:
            print(f"\n총 {len(results)}개 파일 처리 완료\n")
            for filename, text in results.items():
                print(f"\n파일: {filename}")
                print("-" * 50)
                print(text[:200] + "..." if len(text) > 200 else text)
        else:
            print(f"\n{receipts_folder} 폴더에 이미지 파일이 없습니다.")
            print("테스트를 위해 영수증 이미지를 해당 폴더에 추가해주세요.")
    else:
        print(f"\n{receipts_folder} 폴더가 없습니다.")
        print("먼저 폴더를 생성하고 영수증 이미지를 추가해주세요.")
