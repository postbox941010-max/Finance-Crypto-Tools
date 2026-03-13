"""
200일 이동평균선 터치 스캐너
200-Day Moving Average Touch Scanner

거래검토: 200일 이동평균선 기준 -5% ~ +2% 범위의 종목
"""

import yfinance as yf
import pandas as pd
from datetime import datetime
from tabulate import tabulate
import argparse


def get_stock_data(ticker: str, period: str = "1y") -> pd.DataFrame | None:
    """주식 데이터를 가져옵니다."""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        if df.empty or len(df) < 200:
            return None
        return df
    except Exception:
        return None


def calculate_200ma(df: pd.DataFrame) -> float:
    """200일 이동평균을 계산합니다."""
    return df["Close"].rolling(window=200).mean().iloc[-1]


def calculate_ma_deviation(current_price: float, ma200: float) -> float:
    """200일 이동평균선 대비 현재가 괴리율(%)을 계산합니다.
    양수: 이동평균선 위, 음수: 이동평균선 아래
    """
    return ((current_price - ma200) / ma200) * 100


def classify_stock(deviation: float) -> str:
    """종목을 분류합니다.

    거래검토: -5% ~ +2% (이동평균선 근접 구간)
    이동평균선 위: +2% 초과
    이동평균선 아래: -5% 미만
    """
    if -5.0 <= deviation <= 2.0:
        return "거래검토"
    elif deviation > 2.0:
        return "이동평균선 위"
    else:
        return "이동평균선 아래"


def scan_stocks(tickers: list[str]) -> list[dict]:
    """종목 리스트를 스캔하여 200일 이동평균선 분석 결과를 반환합니다."""
    results = []

    for ticker in tickers:
        df = get_stock_data(ticker)
        if df is None:
            print(f"  [건너뜀] {ticker}: 데이터 없음 (200일 미만)")
            continue

        current_price = df["Close"].iloc[-1]
        ma200 = calculate_200ma(df)
        deviation = calculate_ma_deviation(current_price, ma200)
        category = classify_stock(deviation)

        results.append(
            {
                "종목코드": ticker,
                "현재가": round(current_price, 2),
                "200일MA": round(ma200, 2),
                "괴리율(%)": round(deviation, 2),
                "분류": category,
                "기준일": df.index[-1].strftime("%Y-%m-%d"),
            }
        )

    return results


def print_results(results: list[dict]) -> None:
    """결과를 카테고리별로 출력합니다."""
    if not results:
        print("스캔 결과가 없습니다.")
        return

    df_results = pd.DataFrame(results)

    # 거래검토 종목 (핵심: -5% ~ +2%)
    trade_review = df_results[df_results["분류"] == "거래검토"].sort_values("괴리율(%)")
    # 이동평균선 위 종목
    above_ma = df_results[df_results["분류"] == "이동평균선 위"].sort_values("괴리율(%)")
    # 이동평균선 아래 종목
    below_ma = df_results[df_results["분류"] == "이동평균선 아래"].sort_values(
        "괴리율(%)", ascending=False
    )

    print("\n" + "=" * 70)
    print("  200일 이동평균선 터치 스캐너")
    print(f"  기준일: {datetime.now().strftime('%Y-%m-%d')}")
    print("=" * 70)

    # 거래검토 섹션 (주요 관심 구간)
    print(f"\n【 거래검토 】  (-5% ~ +2%)  총 {len(trade_review)}개 종목")
    print("-" * 70)
    if not trade_review.empty:
        print(tabulate(trade_review, headers="keys", tablefmt="simple", index=False, floatfmt=".2f"))
    else:
        print("  해당 종목 없음")

    # 이동평균선 위 섹션
    print(f"\n【 이동평균선 위 】  (+2% 초과)  총 {len(above_ma)}개 종목")
    print("-" * 70)
    if not above_ma.empty:
        print(tabulate(above_ma, headers="keys", tablefmt="simple", index=False, floatfmt=".2f"))
    else:
        print("  해당 종목 없음")

    # 이동평균선 아래 섹션
    print(f"\n【 이동평균선 아래 】  (-5% 미만)  총 {len(below_ma)}개 종목")
    print("-" * 70)
    if not below_ma.empty:
        print(tabulate(below_ma, headers="keys", tablefmt="simple", index=False, floatfmt=".2f"))
    else:
        print("  해당 종목 없음")

    print("\n" + "=" * 70)
    print(f"  전체 {len(results)}개 종목 스캔 완료")
    print("=" * 70 + "\n")


def export_csv(results: list[dict], filename: str = None) -> None:
    """결과를 CSV 파일로 저장합니다."""
    if not results:
        return
    if filename is None:
        filename = f"200ma_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df_results = pd.DataFrame(results)
    df_results.to_csv(filename, index=False, encoding="utf-8-sig")
    print(f"결과 저장: {filename}")


# 기본 관심 종목 리스트 (예시)
DEFAULT_TICKERS = [
    # 국내 주요 종목 (야후 파이낸스 형식)
    "005930.KS",  # 삼성전자
    "000660.KS",  # SK하이닉스
    "035420.KS",  # NAVER
    "051910.KS",  # LG화학
    "006400.KS",  # 삼성SDI
    "035720.KS",  # 카카오
    "207940.KS",  # 삼성바이오로직스
    "068270.KS",  # 셀트리온
    "028260.KS",  # 삼성물산
    "105560.KS",  # KB금융
    # 미국 주요 종목
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "TSLA",
    "META",
    "BRK-B",
    "JPM",
    "V",
]


def main():
    parser = argparse.ArgumentParser(
        description="200일 이동평균선 터치 스캐너",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
분류 기준:
  거래검토  : 200일MA 대비 -5% ~ +2% (이동평균선 근접 구간)
  이동평균선 위  : 200일MA 대비 +2% 초과
  이동평균선 아래: 200일MA 대비 -5% 미만

사용 예시:
  python scanner_200ma.py
  python scanner_200ma.py --tickers AAPL MSFT 005930.KS
  python scanner_200ma.py --csv
        """,
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        default=DEFAULT_TICKERS,
        help="스캔할 종목코드 목록 (기본값: 주요 한국/미국 종목)",
    )
    parser.add_argument("--csv", action="store_true", help="결과를 CSV 파일로 저장")
    parser.add_argument("--output", type=str, help="CSV 출력 파일명")
    args = parser.parse_args()

    print(f"\n총 {len(args.tickers)}개 종목 스캔 시작...\n")
    results = scan_stocks(args.tickers)

    print_results(results)

    if args.csv:
        export_csv(results, args.output)


if __name__ == "__main__":
    main()
