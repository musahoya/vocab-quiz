"""
영수증 텍스트에서 날짜, 금액, 상호명, 카테고리를 파싱하는 모듈
정규표현식을 사용한 데이터 추출 및 카테고리 자동 분류
"""

import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import json
from pathlib import Path

# 로깅 설정
logger = logging.getLogger(__name__)


class DataParser:
    """영수증 데이터 파싱 클래스"""

    def __init__(self, category_config: Optional[str] = None):
        """
        데이터 파서 초기화

        Args:
            category_config: 카테고리 설정 파일 경로 (JSON)
        """
        self.category_rules = self._load_category_rules(category_config)
        logger.info("데이터 파서 초기화 완료")

    def _load_category_rules(self, config_path: Optional[str]) -> Dict[str, List[str]]:
        """
        카테고리 분류 규칙 로드

        Args:
            config_path: 설정 파일 경로

        Returns:
            카테고리별 키워드 딕셔너리
        """
        default_rules = {
            '식비': [
                '카페', '커피', '스타벅스', '투썸', '이디야', '할리스', '빽다방',
                '맘스터치', '맥도날드', '버거킹', '롯데리아', 'KFC',
                '치킨', '피자', '족발', '보쌈', '찜닭', '떡볶이', '김밥',
                '식당', '음식점', '한식', '중식', '일식', '양식', '분식',
                '편의점', 'CU', 'GS25', '세븐일레븐', '이마트24', '미니스톱',
                '베이커리', '빵', '제과', '케이크'
            ],
            '교통비': [
                '택시', '카카오T', '우버', 'UBER', 'T맵택시',
                '주유소', 'GS칼텍스', 'SK에너지', '현대오일뱅크', 'S-OIL',
                '주차', '주차장', '통행료', '하이패스',
                '지하철', '버스', '교통카드', '티머니'
            ],
            '사무용품': [
                '문구', '문구점', '오피스', '다이소', '아트박스',
                '복사', '인쇄', '프린트', '출력',
                '노트', '펜', '볼펜', '연필', '공책',
                '사무실', '사무용', '용품'
            ],
            '생활용품': [
                '마트', '이마트', '홈플러스', '롯데마트', '코스트코',
                '다이소', '세제', '샴푸', '비누', '화장지', '휴지',
                '세탁', '클리닝', '세탁소'
            ],
            '의료': [
                '병원', '의원', '약국', '한의원', '치과', '안과',
                '메디컬', '클리닉', '헬스케어', '진료', '처방'
            ],
            '통신비': [
                '통신', 'SKT', 'KT', 'LG', 'U+',
                '핸드폰', '휴대폰', '요금', '인터넷'
            ],
            '문화생활': [
                '영화', '극장', 'CGV', '롯데시네마', '메가박스',
                '공연', '전시', '박물관', '미술관',
                '도서', '서점', '교보문고', '알라딘',
                '헬스장', '피트니스', '요가'
            ],
            '기타': []  # 분류되지 않은 항목
        }

        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    custom_rules = json.load(f)
                logger.info(f"카테고리 설정 파일 로드: {config_path}")
                return custom_rules
            except Exception as e:
                logger.warning(f"설정 파일 로드 실패, 기본 규칙 사용: {e}")

        return default_rules

    def extract_date(self, text: str) -> Optional[str]:
        """
        텍스트에서 날짜 추출

        Args:
            text: 영수증 텍스트

        Returns:
            날짜 문자열 (YYYY-MM-DD 형식) 또는 None
        """
        # 다양한 날짜 패턴
        patterns = [
            # 2024-01-15, 2024/01/15, 2024.01.15
            r'(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})',
            # 24-01-15, 24/01/15, 24.01.15
            r'(\d{2})[-/.](\d{1,2})[-/.](\d{1,2})',
            # 2024년 01월 15일
            r'(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일',
            # 01월 15일 (현재 연도로 가정)
            r'(\d{1,2})\s*월\s*(\d{1,2})\s*일'
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()

                try:
                    if len(groups) == 4:  # 월일만 있는 경우
                        year = datetime.now().year
                        month = int(groups[0])
                        day = int(groups[1])
                    elif len(groups) == 3:
                        if len(groups[0]) == 2:  # 2자리 연도
                            year = 2000 + int(groups[0])
                        else:  # 4자리 연도
                            year = int(groups[0])
                        month = int(groups[1])
                        day = int(groups[2])
                    else:
                        continue

                    # 유효성 검사
                    date_obj = datetime(year, month, day)
                    return date_obj.strftime('%Y-%m-%d')

                except (ValueError, IndexError):
                    continue

        logger.warning(f"날짜를 찾을 수 없습니다")
        return None

    def extract_amount(self, text: str) -> Optional[int]:
        """
        텍스트에서 금액 추출

        Args:
            text: 영수증 텍스트

        Returns:
            금액 (정수) 또는 None
        """
        # 금액 관련 키워드 찾기
        amount_patterns = [
            # 합계, 총액, 결제금액 등 뒤에 나오는 숫자
            r'(?:합계|총\s*액|결제\s*금액|카드\s*승인\s*금액|승인\s*금액|지불\s*금액|받을\s*금액).*?[\s:]*([\d,]+)\s*원?',
            # 금액: 12,000원
            r'금액\s*[:]\s*([\d,]+)\s*원?',
            # 큰 금액 (쉼표 포함)
            r'([\d,]{4,})\s*원',
            # 작은 금액
            r'(\d{3,})\s*원'
        ]

        amounts = []

        for pattern in amount_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    # 쉼표 제거하고 정수로 변환
                    amount_str = match.group(1).replace(',', '')
                    amount = int(amount_str)

                    # 합리적인 범위의 금액만 (100원 ~ 10,000,000원)
                    if 100 <= amount <= 10000000:
                        amounts.append(amount)
                except (ValueError, IndexError):
                    continue

        if amounts:
            # 가장 큰 금액을 총액으로 가정 (일반적으로 합계가 가장 큼)
            return max(amounts)

        logger.warning(f"금액을 찾을 수 없습니다")
        return None

    def extract_merchant(self, text: str) -> Optional[str]:
        """
        텍스트에서 상호명 추출

        Args:
            text: 영수증 텍스트

        Returns:
            상호명 또는 None
        """
        # 일반적으로 상호명은 영수증 상단에 위치
        lines = text.strip().split('\n')

        # 빈 줄 제거
        lines = [line.strip() for line in lines if line.strip()]

        if not lines:
            return None

        # 상호명 후보 찾기
        merchant_patterns = [
            r'^\[?([가-힣a-zA-Z0-9\s&]+(?:점|마트|식당|카페|병원|약국|주유소|편의점))\]?',
            r'^상\s*호\s*[:]?\s*([가-힣a-zA-Z0-9\s&]+)',
            r'^\(주\)?\s*([가-힣a-zA-Z0-9\s&]+)',
        ]

        # 처음 3줄에서 찾기
        for line in lines[:3]:
            for pattern in merchant_patterns:
                match = re.search(pattern, line)
                if match:
                    merchant = match.group(1).strip()
                    # 너무 짧거나 긴 경우 제외
                    if 2 <= len(merchant) <= 30:
                        return merchant

        # 패턴으로 찾지 못한 경우 첫 번째 줄 사용
        first_line = lines[0]
        # 특수문자 제거
        merchant = re.sub(r'[^\w\s가-힣]', '', first_line).strip()

        if 2 <= len(merchant) <= 30:
            return merchant

        logger.warning(f"상호명을 찾을 수 없습니다")
        return "알 수 없음"

    def classify_category(self, merchant: str, text: str) -> str:
        """
        상호명과 텍스트를 기반으로 카테고리 자동 분류

        Args:
            merchant: 상호명
            text: 영수증 전체 텍스트

        Returns:
            카테고리명
        """
        # 상호명과 텍스트를 합쳐서 검색
        search_text = f"{merchant} {text}".lower()

        # 각 카테고리의 키워드와 매칭
        for category, keywords in self.category_rules.items():
            if category == '기타':
                continue

            for keyword in keywords:
                if keyword.lower() in search_text:
                    logger.debug(f"카테고리 분류: {category} (키워드: {keyword})")
                    return category

        logger.debug(f"카테고리 분류: 기타")
        return '기타'

    def parse_receipt(self, text: str, filename: str = "") -> Dict:
        """
        영수증 텍스트를 파싱하여 구조화된 데이터 생성

        Args:
            text: 영수증 OCR 텍스트
            filename: 파일명 (선택)

        Returns:
            파싱된 데이터 딕셔너리
            {
                'filename': 파일명,
                'date': 날짜,
                'merchant': 상호명,
                'amount': 금액,
                'category': 카테고리,
                'raw_text': 원본 텍스트
            }
        """
        logger.info(f"영수증 파싱 시작: {filename}")

        # 데이터 추출
        date = self.extract_date(text)
        amount = self.extract_amount(text)
        merchant = self.extract_merchant(text)
        category = self.classify_category(merchant or "", text)

        # 날짜가 없으면 현재 날짜 사용
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
            logger.warning(f"날짜를 찾을 수 없어 현재 날짜 사용: {date}")

        result = {
            'filename': filename,
            'date': date,
            'merchant': merchant,
            'amount': amount,
            'category': category,
            'raw_text': text
        }

        logger.info(f"파싱 완료: {merchant} - {amount}원 ({category})")
        return result

    def parse_batch(self, ocr_results: Dict[str, str]) -> List[Dict]:
        """
        여러 영수증 텍스트 일괄 파싱

        Args:
            ocr_results: {파일명: OCR 텍스트} 딕셔너리

        Returns:
            파싱된 데이터 리스트
        """
        parsed_results = []

        for filename, text in ocr_results.items():
            if text:  # 빈 텍스트가 아닌 경우만 처리
                result = self.parse_receipt(text, filename)
                parsed_results.append(result)

        logger.info(f"일괄 파싱 완료: {len(parsed_results)}개 영수증")
        return parsed_results


# 테스트 코드
if __name__ == "__main__":
    print("=" * 50)
    print("데이터 파서 테스트")
    print("=" * 50)

    # 샘플 텍스트
    sample_texts = [
        """
        스타벅스 강남점
        서울 강남구 테헤란로 123
        TEL: 02-1234-5678

        2024-01-15 14:30

        아메리카노(Tall)        4,500
        카페라떼(Grande)        5,500
        ----------------------------
        합계                   10,000원
        카드승인
        """,
        """
        GS칼텍스 주유소
        2024.01.16

        휘발유 40L
        단가: 1,650원

        총액: 66,000원
        카드결제
        """,
        """
        다이소

        24/01/17

        노트 3개              3,000
        볼펜 5개              5,000
        파일                  2,000

        결제금액: 10,000원
        """
    ]

    parser = DataParser()

    for i, text in enumerate(sample_texts, 1):
        print(f"\n테스트 {i}")
        print("-" * 50)
        result = parser.parse_receipt(text, f"sample_{i}.jpg")

        print(f"날짜: {result['date']}")
        print(f"상호: {result['merchant']}")
        print(f"금액: {result['amount']:,}원" if result['amount'] else "금액: 추출 실패")
        print(f"카테고리: {result['category']}")
