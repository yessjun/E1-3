import os
import time

EPSILON = 1e-9
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

CROSS = "Cross"
X = "X"
LABEL_ALIASES = {"+": CROSS, "cross": CROSS, "x": X}


def normalize_label(raw):
    """expected 값과 filter 키를 표준 라벨(Cross, X)로 바꾼다.

    표준 라벨로 바꿀 수 없으면 None을 돌려준다.
    """
    if not isinstance(raw, str):
        return None
    return LABEL_ALIASES.get(raw.strip().lower())


class Matrix:
    """n x n 크기의 패턴 또는 필터."""

    def __init__(self, rows):
        self.size = len(rows)
        self.rows = rows

    @classmethod
    def from_rows(cls, rows, size=None):
        """2차원 리스트를 검증한 뒤 Matrix로 만든다."""
        if not isinstance(rows, list) or not rows:
            raise ValueError("2차원 배열이 아닙니다.")
        n = size if size is not None else len(rows)
        if len(rows) != n:
            raise ValueError("행 개수가 %d개가 아닙니다 (실제 %d개)." % (n, len(rows)))
        values = []
        for row in rows:
            if not isinstance(row, list) or len(row) != n:
                actual = len(row) if isinstance(row, list) else 0
                raise ValueError("열 개수가 %d개가 아닌 행이 있습니다 (실제 %d개)." % (n, actual))
            values.append([float(v) for v in row])
        return cls(values)

    def get(self, r, c):
        return self.rows[r][c]

    def set(self, r, c, value):
        self.rows[r][c] = float(value)

    def to_flat(self):
        """2차원 저장을 길이 N^2의 1차원 리스트로 펼친다."""
        flat = []
        for row in self.rows:
            for value in row:
                flat.append(value)
        return flat


def mac(pattern, filt):
    """패턴과 필터를 위치별로 곱해 모두 더한 점수를 돌려준다."""
    score = 0.0
    for r in range(pattern.size):
        for c in range(pattern.size):
            score += pattern.get(r, c) * filt.get(r, c)
    return score


def decide(score_a, score_b, label_a, label_b):
    """두 점수를 허용오차 기준으로 비교해 이긴 쪽 라벨을 돌려준다.

    차이가 허용오차보다 작으면 동점으로 보고 None을 돌려준다.
    """
    if abs(score_a - score_b) < EPSILON:
        return None
    return label_a if score_a > score_b else label_b


def measure(fn, pattern, filt, repeat=10):
    """연산 함수 호출 구간만 감싸 repeat회 반복하고 평균 시간(ms)을 돌려준다."""
    elapsed = 0.0
    for _ in range(repeat):
        start = time.perf_counter()
        fn(pattern, filt)
        elapsed += time.perf_counter() - start
    return elapsed / repeat * 1000


def cell(text, width, right=False):
    """한글이 두 칸을 차지하는 것을 감안해 폭을 맞춘다."""
    used = sum(2 if ord(ch) >= 0x1100 else 1 for ch in text)
    padding = " " * max(0, width - used)
    return padding + text if right else text + padding


def print_perf_table(rows):
    """크기, 평균 시간(ms), 연산 횟수(N^2) 표를 출력한다."""
    print(cell("크기", 10) + cell("평균 시간(ms)", 16, True) + cell("연산 횟수", 12, True))
    print("-" * 38)
    for size, avg_ms in rows:
        print(
            cell("%dx%d" % (size, size), 10)
            + cell("%.4f" % avg_ms, 16, True)
            + cell(str(size * size), 12, True)
        )


def read_row(size):
    """한 줄을 읽어 size개의 실수 리스트로 바꾼다."""
    line = input()
    parts = line.split()
    if len(parts) != size:
        raise ValueError(
            "입력 형식 오류: 각 줄에 %d개의 숫자를 공백으로 구분해 입력하세요." % size
        )
    row = []
    for part in parts:
        try:
            row.append(float(part))
        except ValueError:
            raise ValueError("입력 형식 오류: 숫자가 아닌 값이 있습니다 (%s)." % part)
    return row


def read_matrix(title, size):
    """size줄을 입력받아 Matrix로 만든다. 잘못된 줄은 안내 후 다시 입력받는다."""
    print("%s (%d줄 입력, 공백 구분)" % (title, size))
    rows = []
    while len(rows) < size:
        try:
            rows.append(read_row(size))
        except ValueError as error:
            print(error)
    return Matrix.from_rows(rows, size)


def print_matrix(title, matrix):
    print(title)
    for row in matrix.rows:
        print("  " + " ".join("%g" % value for value in row))


def run_mode1():
    """3x3 필터 두 개와 패턴을 입력받아 판정한다."""
    size = 3
    print()
    print("[1] 필터 입력")
    filter_a = read_matrix("필터 A", size)
    print()
    filter_b = read_matrix("필터 B", size)

    print()
    print("[2] 저장 확인")
    print_matrix("필터 A", filter_a)
    print_matrix("필터 B", filter_b)

    print()
    print("[3] 패턴 입력")
    pattern = read_matrix("패턴", size)

    print()
    print("[4] MAC 결과")
    score_a = mac(pattern, filter_a)
    score_b = mac(pattern, filter_b)
    print("A 점수:", score_a)
    print("B 점수:", score_b)
    winner = decide(score_a, score_b, "A", "B")
    if winner is None:
        print("판정: 판정 불가 (|A-B| < %g)" % EPSILON)
    else:
        print("판정:", winner)

    print()
    print("[5] 성능 분석 (평균/10회)")
    print_perf_table([(size, measure(mac, pattern, filter_a))])


def main():
    print("=== Mini NPU Simulator ===")
    while True:
        print()
        print("[모드 선택]")
        print("1. 사용자 입력 (3x3)")
        print("2. data.json 분석")
        choice = input("선택: ").strip()
        if choice == "1":
            run_mode1()
            return
        print("1 또는 2를 입력하세요.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
        print("입력이 중단되어 프로그램을 종료합니다.")
