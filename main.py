import json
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


def mac_flat(pattern, filt):
    """1차원으로 펼친 패턴과 필터의 MAC 연산."""
    score = 0.0
    for i in range(len(pattern)):
        score += pattern[i] * filt[i]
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


def generate_pattern(size, kind):
    """크기 N의 십자가 또는 X 패턴을 만든다."""
    label = normalize_label(kind)
    if label is None:
        raise ValueError("Cross 또는 X만 생성할 수 있습니다 (%r)." % kind)
    rows = [[0.0] * size for _ in range(size)]
    middle = size // 2
    for i in range(size):
        if label == CROSS:
            rows[middle][i] = 1.0
            rows[i][middle] = 1.0
        else:
            rows[i][i] = 1.0
            rows[i][size - 1 - i] = 1.0
    return Matrix(rows)


def print_compare_table(rows):
    """2차원 접근과 1차원 접근의 평균 시간을 나란히 출력한다."""
    print(
        cell("크기", 10)
        + cell("2차원(ms)", 14, True)
        + cell("1차원(ms)", 14, True)
        + cell("감소율", 10, True)
    )
    print("-" * 48)
    for size, ms_2d, ms_1d in rows:
        rate = (ms_2d - ms_1d) / ms_2d * 100 if ms_2d else 0.0
        print(
            cell("%dx%d" % (size, size), 10)
            + cell("%.4f" % ms_2d, 14, True)
            + cell("%.4f" % ms_1d, 14, True)
            + cell("%.1f%%" % rate, 10, True)
        )


def parse_row(line, size):
    """입력 한 줄을 size개의 실수 리스트로 바꾼다."""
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
        line = input()
        if not rows and normalize_label(line) is not None:
            return generate_pattern(size, line)
        try:
            rows.append(parse_row(line, size))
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
    print("cross 또는 x 만 입력하면 해당 패턴을 자동으로 만듭니다.")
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


def load_data(path):
    """data.json을 읽고 최소 구조를 검증한다."""
    with open(path, encoding="utf-8") as data_file:
        data = json.load(data_file)
    if not isinstance(data, dict):
        raise ValueError("최상위가 객체가 아닙니다.")
    for key in ("filters", "patterns"):
        if not isinstance(data.get(key), dict):
            raise ValueError("'%s' 항목이 없거나 객체가 아닙니다." % key)
    return data


def size_of_key(key):
    """size_5, size_5_1 같은 키에서 크기 N을 뽑는다."""
    parts = key.split("_")
    if len(parts) < 2 or parts[0] != "size" or not parts[1].isdigit():
        raise ValueError("키 형식이 size_N 또는 size_N_idx가 아닙니다.")
    return int(parts[1])


def load_filter_set(size_key, raw):
    """한 크기의 필터 두 개를 표준 라벨을 키로 하는 사전으로 만든다."""
    size = size_of_key(size_key)
    if not isinstance(raw, dict):
        raise ValueError("필터 항목이 객체가 아닙니다.")
    filter_set = {}
    for raw_label, rows in raw.items():
        label = normalize_label(raw_label)
        if label is None:
            raise ValueError("알 수 없는 필터 키입니다 (%s)." % raw_label)
        filter_set[label] = Matrix.from_rows(rows, size)
    for label in (CROSS, X):
        if label not in filter_set:
            raise ValueError("%s 필터가 없습니다." % label)
    return filter_set


def evaluate_case(key, case, filters):
    """패턴 하나를 판정한다. 스키마 문제는 예외 대신 FAIL 사유로 돌려준다."""
    result = {
        "key": key,
        "pattern": None,
        "scores": None,
        "verdict": None,
        "expected": None,
        "passed": False,
        "reason": "",
    }
    try:
        size = size_of_key(key)
        if not isinstance(case, dict):
            raise ValueError("패턴 항목이 객체가 아닙니다.")
        size_key = "size_%d" % size
        if size_key not in filters:
            raise ValueError("%s 필터가 없습니다." % size_key)
        pattern = Matrix.from_rows(case.get("input"), size)
        expected = normalize_label(case.get("expected"))
        if expected is None:
            raise ValueError("expected 값을 표준 라벨로 바꿀 수 없습니다 (%r)." % case.get("expected"))
    except (ValueError, TypeError) as error:
        result["reason"] = str(error)
        return result

    filter_set = filters[size_key]
    result["pattern"] = pattern
    score_cross = mac(pattern, filter_set[CROSS])
    score_x = mac(pattern, filter_set[X])
    verdict = decide(score_cross, score_x, CROSS, X)

    result["scores"] = (score_cross, score_x)
    result["verdict"] = verdict if verdict is not None else "UNDECIDED"
    result["expected"] = expected
    result["passed"] = verdict == expected
    if verdict is None:
        result["reason"] = "두 점수 차이가 %g 미만이라 동점으로 처리" % EPSILON
    elif not result["passed"]:
        result["reason"] = "판정 %s, expected %s" % (verdict, expected)
    return result


def print_case(result):
    print("--- %s ---" % result["key"])
    if result["scores"] is None:
        print("FAIL (%s)" % result["reason"])
        return
    score_cross, score_x = result["scores"]
    print("Cross 점수:", score_cross)
    print("X 점수:", score_x)
    line = "판정: %s | expected: %s | %s" % (
        result["verdict"],
        result["expected"],
        "PASS" if result["passed"] else "FAIL",
    )
    if not result["passed"] and result["verdict"] == "UNDECIDED":
        line += " (동점 규칙)"
    print(line)


def run_mode2():
    """data.json의 필터와 패턴을 불러 일괄 판정한다."""
    print()
    print("[1] 필터 로드")
    try:
        data = load_data(DATA_FILE)
    except json.JSONDecodeError as error:
        print("data.json의 JSON 형식이 올바르지 않습니다: %s" % error)
        return
    except (OSError, ValueError) as error:
        print("data.json을 읽을 수 없습니다: %s" % error)
        return

    filters = {}
    for size_key, raw in data["filters"].items():
        try:
            filters[size_key] = load_filter_set(size_key, raw)
        except (ValueError, TypeError) as error:
            print("%-8s 필터 로드 실패: %s" % (size_key, error))
            continue
        print("%-8s 필터 로드 완료 (%s, %s)" % (size_key, CROSS, X))

    print()
    print("[2] 패턴 분석 (라벨 정규화 적용)")
    results = []
    samples = {}
    for key, case in data["patterns"].items():
        result = evaluate_case(key, case, filters)
        results.append(result)
        print_case(result)
        if result["pattern"] is not None:
            samples.setdefault(result["pattern"].size, result["pattern"])

    pairs = [(3, generate_pattern(3, X), generate_pattern(3, CROSS))]
    for size in sorted(samples):
        pairs.append((size, samples[size], filters["size_%d" % size][CROSS]))

    rows = []
    for size, pattern, filt in pairs:
        ms_2d = measure(mac, pattern, filt)
        ms_1d = measure(mac_flat, pattern.to_flat(), filt.to_flat())
        rows.append((size, ms_2d, ms_1d))

    print()
    print("[3] 성능 분석 (평균/10회)")
    print_perf_table([(size, ms_2d) for size, ms_2d, _ in rows])

    print()
    print("2차원 접근과 1차원 접근 비교 (같은 입력, 같은 10회)")
    print_compare_table(rows)

    failed = [result for result in results if not result["passed"]]
    print()
    print("[4] 결과 요약")
    print("총 테스트: %d개" % len(results))
    print("통과: %d개" % (len(results) - len(failed)))
    print("실패: %d개" % len(failed))
    if failed:
        print()
        print("실패 케이스:")
        for result in failed:
            print("- %s: %s" % (result["key"], result["reason"]))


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
        if choice == "2":
            run_mode2()
            return
        print("1 또는 2를 입력하세요.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
        print("입력이 중단되어 프로그램을 종료합니다.")
