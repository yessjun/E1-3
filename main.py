import os

EPSILON = 1e-9
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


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
