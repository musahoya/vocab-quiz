"""
파싱된 영수증 데이터를 엑셀 파일로 생성하는 모듈
pandas와 xlsxwriter를 사용한 고급 엑셀 기능 구현
"""

import logging
from typing import List, Dict
from datetime import datetime
import pandas as pd
from pathlib import Path

# 로깅 설정
logger = logging.getLogger(__name__)


class ExcelGenerator:
    """영수증 데이터 엑셀 생성 클래스"""

    def __init__(self, output_dir: str = "./output"):
        """
        엑셀 생성기 초기화

        Args:
            output_dir: 출력 디렉토리 경로
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        logger.info(f"엑셀 생성기 초기화 완료: {self.output_dir}")

    def create_detail_sheet(self, df: pd.DataFrame, writer: pd.ExcelWriter,
                           sheet_name: str = '상세내역') -> None:
        """
        상세 내역 시트 생성

        Args:
            df: 영수증 데이터 DataFrame
            writer: ExcelWriter 객체
            sheet_name: 시트 이름
        """
        # 데이터 정렬 (날짜순)
        df_sorted = df.sort_values('date', ascending=False)

        # 엑셀로 저장
        df_sorted.to_excel(writer, sheet_name=sheet_name, index=False)

        # 워크시트 가져오기
        workbook = writer.book
        worksheet = writer.sheets[sheet_name]

        # 포맷 정의
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })

        money_format = workbook.add_format({
            'num_format': '#,##0',
            'align': 'right'
        })

        date_format = workbook.add_format({
            'num_format': 'yyyy-mm-dd',
            'align': 'center'
        })

        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter'
        })

        # 헤더 포맷 적용
        for col_num, value in enumerate(df_sorted.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # 날짜 열 포맷
        if 'date' in df_sorted.columns:
            date_col = df_sorted.columns.get_loc('date')
            worksheet.set_column(date_col, date_col, 12, date_format)

        # 금액 열 포맷
        if 'amount' in df_sorted.columns:
            amount_col = df_sorted.columns.get_loc('amount')
            worksheet.set_column(amount_col, amount_col, 15, money_format)

        # 카테고리 열 포맷
        if 'category' in df_sorted.columns:
            category_col = df_sorted.columns.get_loc('category')
            worksheet.set_column(category_col, category_col, 12, center_format)

        # 상호명 열 너비
        if 'merchant' in df_sorted.columns:
            merchant_col = df_sorted.columns.get_loc('merchant')
            worksheet.set_column(merchant_col, merchant_col, 25)

        # 파일명 열 너비
        if 'filename' in df_sorted.columns:
            filename_col = df_sorted.columns.get_loc('filename')
            worksheet.set_column(filename_col, filename_col, 20)

        logger.info(f"상세내역 시트 생성 완료: {len(df_sorted)}개 항목")

    def create_category_summary(self, df: pd.DataFrame, writer: pd.ExcelWriter,
                               sheet_name: str = '카테고리별요약') -> None:
        """
        카테고리별 요약 시트 생성

        Args:
            df: 영수증 데이터 DataFrame
            writer: ExcelWriter 객체
            sheet_name: 시트 이름
        """
        # 카테고리별 집계
        summary = df.groupby('category').agg({
            'amount': ['sum', 'count', 'mean']
        }).round(0)

        summary.columns = ['총액', '건수', '평균금액']
        summary = summary.sort_values('총액', ascending=False)
        summary = summary.reset_index()

        # 비율 계산
        total_amount = summary['총액'].sum()
        summary['비율(%)'] = (summary['총액'] / total_amount * 100).round(1)

        # 엑셀로 저장
        summary.to_excel(writer, sheet_name=sheet_name, index=False)

        # 워크시트 가져오기
        workbook = writer.book
        worksheet = writer.sheets[sheet_name]

        # 포맷 정의
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#70AD47',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })

        money_format = workbook.add_format({
            'num_format': '#,##0',
            'align': 'right'
        })

        percent_format = workbook.add_format({
            'num_format': '0.0',
            'align': 'right'
        })

        center_format = workbook.add_format({
            'align': 'center'
        })

        # 헤더 포맷 적용
        for col_num, value in enumerate(summary.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # 열 포맷 및 너비 설정
        worksheet.set_column(0, 0, 15, center_format)  # 카테고리
        worksheet.set_column(1, 1, 15, money_format)   # 총액
        worksheet.set_column(2, 2, 10, center_format)  # 건수
        worksheet.set_column(3, 3, 15, money_format)   # 평균금액
        worksheet.set_column(4, 4, 12, percent_format) # 비율

        # 합계 행 추가
        total_row = len(summary) + 1
        worksheet.write(total_row, 0, '합계', header_format)
        worksheet.write(total_row, 1, summary['총액'].sum(), money_format)
        worksheet.write(total_row, 2, summary['건수'].sum(), center_format)
        worksheet.write(total_row, 3, '', money_format)
        worksheet.write(total_row, 4, 100.0, percent_format)

        # 차트 추가
        chart = workbook.add_chart({'type': 'pie'})
        chart.add_series({
            'name': '카테고리별 지출',
            'categories': [sheet_name, 1, 0, len(summary), 0],
            'values': [sheet_name, 1, 1, len(summary), 1],
            'data_labels': {'percentage': True, 'category': True},
        })
        chart.set_title({'name': '카테고리별 지출 비율'})
        chart.set_style(10)
        worksheet.insert_chart('G2', chart, {'x_scale': 1.5, 'y_scale': 1.5})

        logger.info(f"카테고리별 요약 시트 생성 완료")

    def create_monthly_summary(self, df: pd.DataFrame, writer: pd.ExcelWriter,
                              sheet_name: str = '월별요약') -> None:
        """
        월별 요약 시트 생성

        Args:
            df: 영수증 데이터 DataFrame
            writer: ExcelWriter 객체
            sheet_name: 시트 이름
        """
        # 날짜를 datetime으로 변환
        df['date_obj'] = pd.to_datetime(df['date'])
        df['year_month'] = df['date_obj'].dt.to_period('M').astype(str)

        # 월별 집계
        monthly = df.groupby('year_month').agg({
            'amount': ['sum', 'count', 'mean']
        }).round(0)

        monthly.columns = ['총액', '건수', '평균금액']
        monthly = monthly.sort_index(ascending=False)
        monthly = monthly.reset_index()
        monthly.columns = ['년월', '총액', '건수', '평균금액']

        # 엑셀로 저장
        monthly.to_excel(writer, sheet_name=sheet_name, index=False)

        # 워크시트 가져오기
        workbook = writer.book
        worksheet = writer.sheets[sheet_name]

        # 포맷 정의
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FFC000',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })

        money_format = workbook.add_format({
            'num_format': '#,##0',
            'align': 'right'
        })

        center_format = workbook.add_format({
            'align': 'center'
        })

        # 헤더 포맷 적용
        for col_num, value in enumerate(monthly.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # 열 포맷 및 너비 설정
        worksheet.set_column(0, 0, 12, center_format)  # 년월
        worksheet.set_column(1, 1, 15, money_format)   # 총액
        worksheet.set_column(2, 2, 10, center_format)  # 건수
        worksheet.set_column(3, 3, 15, money_format)   # 평균금액

        # 차트 추가
        chart = workbook.add_chart({'type': 'column'})
        chart.add_series({
            'name': '월별 지출',
            'categories': [sheet_name, 1, 0, len(monthly), 0],
            'values': [sheet_name, 1, 1, len(monthly), 1],
        })
        chart.set_title({'name': '월별 지출 추이'})
        chart.set_x_axis({'name': '월'})
        chart.set_y_axis({'name': '금액 (원)'})
        chart.set_style(11)
        worksheet.insert_chart('F2', chart, {'x_scale': 1.5, 'y_scale': 1.5})

        logger.info(f"월별 요약 시트 생성 완료")

    def create_date_category_pivot(self, df: pd.DataFrame, writer: pd.ExcelWriter,
                                   sheet_name: str = '월별_카테고리별') -> None:
        """
        월별-카테고리별 피벗 테이블 시트 생성

        Args:
            df: 영수증 데이터 DataFrame
            writer: ExcelWriter 객체
            sheet_name: 시트 이름
        """
        # 날짜를 datetime으로 변환
        df['date_obj'] = pd.to_datetime(df['date'])
        df['year_month'] = df['date_obj'].dt.to_period('M').astype(str)

        # 피벗 테이블 생성
        pivot = pd.pivot_table(
            df,
            values='amount',
            index='year_month',
            columns='category',
            aggfunc='sum',
            fill_value=0
        ).round(0)

        # 합계 열 추가
        pivot['합계'] = pivot.sum(axis=1)

        # 정렬
        pivot = pivot.sort_index(ascending=False)
        pivot = pivot.reset_index()

        # 엑셀로 저장
        pivot.to_excel(writer, sheet_name=sheet_name, index=False)

        # 워크시트 가져오기
        workbook = writer.book
        worksheet = writer.sheets[sheet_name]

        # 포맷 정의
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#9966FF',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })

        money_format = workbook.add_format({
            'num_format': '#,##0',
            'align': 'right'
        })

        # 헤더 포맷 적용
        for col_num, value in enumerate(pivot.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # 모든 숫자 열에 금액 포맷 적용
        for col_num in range(1, len(pivot.columns)):
            worksheet.set_column(col_num, col_num, 12, money_format)

        # 첫 번째 열 (년월) 너비
        worksheet.set_column(0, 0, 12)

        logger.info(f"월별-카테고리별 피벗 시트 생성 완료")

    def generate_excel(self, data: List[Dict], filename: str = None) -> str:
        """
        영수증 데이터로부터 엑셀 파일 생성

        Args:
            data: 파싱된 영수증 데이터 리스트
            filename: 출력 파일명 (None이면 자동 생성)

        Returns:
            생성된 파일 경로
        """
        if not data:
            logger.warning("생성할 데이터가 없습니다")
            return None

        # DataFrame 생성
        df = pd.DataFrame(data)

        # 필요한 열만 선택
        columns_to_keep = ['filename', 'date', 'merchant', 'amount', 'category']
        df = df[[col for col in columns_to_keep if col in df.columns]]

        # 금액이 None인 경우 0으로 처리
        if 'amount' in df.columns:
            df['amount'] = df['amount'].fillna(0).astype(int)

        # 파일명 생성
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'receipt_summary_{timestamp}.xlsx'

        output_path = self.output_dir / filename

        # ExcelWriter 생성
        logger.info(f"엑셀 파일 생성 중: {output_path}")
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            # 1. 상세내역 시트
            self.create_detail_sheet(df, writer)

            # 2. 카테고리별 요약 시트
            self.create_category_summary(df, writer)

            # 3. 월별 요약 시트
            self.create_monthly_summary(df, writer)

            # 4. 월별-카테고리별 피벗 시트
            self.create_date_category_pivot(df, writer)

        logger.info(f"엑셀 파일 생성 완료: {output_path}")
        return str(output_path)


# 테스트 코드
if __name__ == "__main__":
    print("=" * 50)
    print("엑셀 생성기 테스트")
    print("=" * 50)

    # 샘플 데이터
    sample_data = [
        {
            'filename': 'receipt_001.jpg',
            'date': '2024-01-15',
            'merchant': '스타벅스 강남점',
            'amount': 10000,
            'category': '식비'
        },
        {
            'filename': 'receipt_002.jpg',
            'date': '2024-01-16',
            'merchant': 'GS칼텍스 주유소',
            'amount': 66000,
            'category': '교통비'
        },
        {
            'filename': 'receipt_003.jpg',
            'date': '2024-01-17',
            'merchant': '다이소',
            'amount': 10000,
            'category': '사무용품'
        },
        {
            'filename': 'receipt_004.jpg',
            'date': '2024-02-01',
            'merchant': '이마트',
            'amount': 45000,
            'category': '생활용품'
        },
        {
            'filename': 'receipt_005.jpg',
            'date': '2024-02-03',
            'merchant': '맥도날드',
            'amount': 8500,
            'category': '식비'
        },
    ]

    # 엑셀 생성기 초기화
    generator = ExcelGenerator()

    # 엑셀 파일 생성
    output_file = generator.generate_excel(sample_data, 'test_receipt_summary.xlsx')

    if output_file:
        print(f"\n✓ 엑셀 파일 생성 완료!")
        print(f"  파일 위치: {output_file}")
        print(f"\n생성된 시트:")
        print("  1. 상세내역")
        print("  2. 카테고리별요약 (차트 포함)")
        print("  3. 월별요약 (차트 포함)")
        print("  4. 월별_카테고리별 (피벗 테이블)")
    else:
        print("\n✗ 엑셀 파일 생성 실패")
