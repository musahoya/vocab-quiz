#!/usr/bin/env python3
"""
영수증 OCR 자동 정리 프로그램 메인 실행 파일

영수증 이미지에서 텍스트를 추출하고 자동으로 엑셀로 정리하는 프로그램
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from tqdm import tqdm

from ocr_processor import OCRProcessor
from data_parser import DataParser
from excel_generator import ExcelGenerator

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('receipt_organizer.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def print_banner():
    """프로그램 배너 출력"""
    banner = """
    ╔════════════════════════════════════════════════════════════╗
    ║                                                            ║
    ║         영수증 OCR 자동 정리 프로그램 v1.0                ║
    ║                                                            ║
    ║         Receipt OCR Organizer                              ║
    ║                                                            ║
    ╚════════════════════════════════════════════════════════════╝
    """
    print(banner)


def validate_input(receipts_path: str) -> bool:
    """
    입력 경로 유효성 검사

    Args:
        receipts_path: 영수증 이미지 폴더 경로

    Returns:
        유효 여부
    """
    if not os.path.exists(receipts_path):
        logger.error(f"❌ 경로를 찾을 수 없습니다: {receipts_path}")
        return False

    if not os.path.isdir(receipts_path):
        logger.error(f"❌ 폴더가 아닙니다: {receipts_path}")
        return False

    # 이미지 파일 확인
    image_extensions = ['.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG']
    image_files = []
    for ext in image_extensions:
        image_files.extend(Path(receipts_path).glob(f'*{ext}'))

    if not image_files:
        logger.warning(f"⚠️  폴더에 이미지 파일이 없습니다: {receipts_path}")
        return False

    logger.info(f"✓ {len(image_files)}개의 이미지 파일 발견")
    return True


def process_receipts(receipts_path: str, output_filename: str = None,
                    use_gpu: bool = False, category_config: str = None,
                    preprocess: bool = True) -> str:
    """
    영수증 처리 메인 함수

    Args:
        receipts_path: 영수증 이미지 폴더 경로
        output_filename: 출력 파일명
        use_gpu: GPU 사용 여부
        category_config: 카테고리 설정 파일 경로
        preprocess: 이미지 전처리 사용 여부

    Returns:
        생성된 엑셀 파일 경로
    """
    try:
        # 1. OCR 프로세서 초기화
        logger.info("=" * 60)
        logger.info("1단계: OCR 프로세서 초기화")
        logger.info("=" * 60)
        ocr_processor = OCRProcessor(languages=['ko', 'en'], gpu=use_gpu)

        # 2. 텍스트 추출
        logger.info("\n" + "=" * 60)
        logger.info("2단계: 영수증 이미지에서 텍스트 추출")
        logger.info("=" * 60)
        ocr_results = ocr_processor.batch_extract(
            receipts_path,
            preprocess=preprocess
        )

        if not ocr_results:
            logger.error("❌ 추출된 텍스트가 없습니다.")
            return None

        logger.info(f"✓ {len(ocr_results)}개 파일에서 텍스트 추출 완료")

        # 3. 데이터 파싱
        logger.info("\n" + "=" * 60)
        logger.info("3단계: 텍스트 데이터 파싱 (날짜, 금액, 상호, 카테고리)")
        logger.info("=" * 60)
        parser = DataParser(category_config=category_config)
        parsed_data = parser.parse_batch(ocr_results)

        if not parsed_data:
            logger.error("❌ 파싱된 데이터가 없습니다.")
            return None

        logger.info(f"✓ {len(parsed_data)}개 영수증 파싱 완료")

        # 파싱 결과 요약
        total_amount = sum(item['amount'] for item in parsed_data if item['amount'])
        categories = set(item['category'] for item in parsed_data)

        logger.info(f"\n📊 파싱 결과 요약:")
        logger.info(f"  - 총 영수증 수: {len(parsed_data)}개")
        logger.info(f"  - 총 금액: {total_amount:,}원")
        logger.info(f"  - 카테고리: {', '.join(sorted(categories))}")

        # 4. 엑셀 파일 생성
        logger.info("\n" + "=" * 60)
        logger.info("4단계: 엑셀 파일 생성")
        logger.info("=" * 60)
        excel_generator = ExcelGenerator(output_dir="./output")
        output_file = excel_generator.generate_excel(
            parsed_data,
            filename=output_filename
        )

        if output_file:
            logger.info(f"\n✓ 처리 완료!")
            logger.info(f"  📄 엑셀 파일: {output_file}")
            logger.info(f"\n생성된 시트:")
            logger.info(f"  1. 상세내역 - 전체 영수증 목록")
            logger.info(f"  2. 카테고리별요약 - 카테고리별 통계 및 차트")
            logger.info(f"  3. 월별요약 - 월별 지출 추이 및 차트")
            logger.info(f"  4. 월별_카테고리별 - 교차 분석 피벗 테이블")

        return output_file

    except Exception as e:
        logger.error(f"❌ 처리 중 오류 발생: {e}", exc_info=True)
        return None


def main():
    """메인 실행 함수"""
    print_banner()

    # 명령줄 인자 파싱
    parser = argparse.ArgumentParser(
        description='영수증 이미지를 OCR로 읽고 자동으로 엑셀 파일로 정리합니다.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  # 기본 사용 (receipts 폴더)
  python main.py

  # 특정 폴더 지정
  python main.py -i ./my_receipts

  # 출력 파일명 지정
  python main.py -o 2024년_1월_영수증.xlsx

  # GPU 사용 (CUDA 설치 필요)
  python main.py --gpu

  # 이미지 전처리 비활성화
  python main.py --no-preprocess

  # 카테고리 설정 파일 사용
  python main.py -c category_config.json
        """
    )

    parser.add_argument(
        '-i', '--input',
        default='./receipts',
        help='영수증 이미지 폴더 경로 (기본값: ./receipts)'
    )

    parser.add_argument(
        '-o', '--output',
        help='출력 엑셀 파일명 (기본값: receipt_summary_YYYYMMDD_HHMMSS.xlsx)'
    )

    parser.add_argument(
        '--gpu',
        action='store_true',
        help='GPU 가속 사용 (CUDA가 설치된 경우)'
    )

    parser.add_argument(
        '-c', '--category-config',
        help='카테고리 분류 규칙 설정 파일 (JSON)'
    )

    parser.add_argument(
        '--no-preprocess',
        action='store_true',
        help='이미지 전처리 비활성화'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='상세 로그 출력'
    )

    args = parser.parse_args()

    # 로그 레벨 설정
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # 입력 경로 검증
    if not validate_input(args.input):
        logger.error("\n❌ 입력 경로를 확인해주세요.")
        logger.info(f"\n💡 사용법:")
        logger.info(f"   1. '{args.input}' 폴더에 영수증 이미지를 넣어주세요.")
        logger.info(f"   2. 또는 -i 옵션으로 다른 폴더를 지정하세요.")
        logger.info(f"\n   예: python main.py -i /path/to/receipts")
        return 1

    # 영수증 처리
    output_file = process_receipts(
        receipts_path=args.input,
        output_filename=args.output,
        use_gpu=args.gpu,
        category_config=args.category_config,
        preprocess=not args.no_preprocess
    )

    if output_file:
        print("\n" + "=" * 60)
        print("✅ 처리 완료!")
        print("=" * 60)
        print(f"\n📂 출력 파일: {output_file}")
        print(f"\n💡 Tip: 엑셀 파일을 열어서 결과를 확인하세요.")
        print(f"    잘못 인식된 항목은 수동으로 수정할 수 있습니다.")
        return 0
    else:
        print("\n" + "=" * 60)
        print("❌ 처리 실패")
        print("=" * 60)
        print(f"\n로그 파일을 확인하세요: receipt_organizer.log")
        return 1


if __name__ == "__main__":
    sys.exit(main())
