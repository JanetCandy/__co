
import math
import random
from typing import Callable, List, Sequence


def num_diff_1d(f: Callable[[float], float], x: float, h: float = 1e-6) -> float:
    """中心差分法計算單變數函數 f 在 x 的導數 f'(x)"""
    return (f(x + h) - f(x - h)) / (2.0 * h)


def num_integrate_1d(
    f: Callable[[float], float], low: float, high: float, steps: int = 10000
) -> float:
    """複合梯形法計算單變數函數 f 在 [low, high] 的定積分"""
    if steps <= 0:
        raise ValueError("steps 必須大於 0")
    h = (high - low) / steps
    total = 0.5 * (f(low) + f(high))
    for i in range(1, steps):
        total += f(low + i * h)
    return total * h



def mc_integrate_1d(
    f: Callable[[float], float],
    low: float,
    high: float,
    samples: int = 100000,
    seed: int | None = 42,
) -> float:
    """蒙地卡羅法計算單變數函數 f 在 [low, high] 的定積分"""
    if samples <= 0:
        raise ValueError("samples 必須大於 0")
    rng = random.Random(seed)
    width = high - low
    total = 0.0
    for _ in range(samples):
        x = low + width * rng.random()
        total += f(x)
    return width * (total / samples)



def num_gradient_nd(
    f: Callable[[Sequence[float]], float],
    x: Sequence[float],
    h: float = 1e-6,
) -> List[float]:
    """中心差分法計算 n 變數函數 f 在點 x 的梯度向量 ∇f(x)"""
    grad: List[float] = []
    base = list(x)
    for i in range(len(base)):
        x_plus = base.copy()
        x_minus = base.copy()
        x_plus[i] += h
        x_minus[i] -= h
        grad.append((f(x_plus) - f(x_minus)) / (2.0 * h))
    return grad


def num_hypervolume_nd(
    low: Sequence[float], high: Sequence[float], steps_per_dim: int = 20
) -> float:
    """數值網格法計算 [low_i, high_i] 超矩形區域的超體積（維度維度高時網格數呈指數成長）"""
    if len(low) != len(high) or len(low) == 0:
        raise ValueError("low 與 high 必須為相同長度的非空序列")
    volume = 1.0
    for a, b in zip(low, high):
        if b < a:
            raise ValueError("high 不可小於 low")
        # 若要對指標函數 1_{x in [low, high]} 做數值積分，體積即各維邊長乘積
        # 這裡同時以均勻分段驗證積分值
        h = (b - a) / steps_per_dim
        acc = 0.0
        for i in range(steps_per_dim):
            _ = a + (i + 0.5) * h
            acc += h
        volume *= acc
    return volume



def mc_hypervolume_nd(
    low: Sequence[float],
    high: Sequence[float],
    inside_fn: Callable[[Sequence[float]], bool] | None = None,
    samples: int = 100000,
    seed: int | None = 42,
) -> float:
    """
    蒙地卡羅法計算包圍盒 [low, high] 內滿足 inside_fn(x) 條件區域的超體積。
    若 inside_fn 為 None，則計算整個超矩形包圍盒的超體積。
    """
    if len(low) != len(high) or len(low) == 0:
        raise ValueError("low 與 high 必須為相同長度的非空序列")
    if samples <= 0:
        raise ValueError("samples 必須大於 0")

    box_volume = 1.0
    for a, b in zip(low, high):
        if b < a:
            raise ValueError("high 不可小於 low")
        box_volume *= (b - a)

    if inside_fn is None:
        return box_volume

    rng = random.Random(seed)
    ndim = len(low)
    hits = 0
    for _ in range(samples):
        pt = [low[d] + (high[d] - low[d]) * rng.random() for d in range(ndim)]
        if inside_fn(pt):
            hits += 1
    return box_volume * (hits / samples)



def integral(
    f: Callable[[Sequence[float]], float],
    low: Sequence[float],
    high: Sequence[float],
    steps_per_dim: int = 10,
    max_grid_points: int = 2_000_000,
) -> float:
    """
    黎曼積分法計算 n 變數函數 f 在 [low, high] 的積分。
    n 為 low, high 的陣列長度。
    """
    n = len(low)
    if n != len(high) or n == 0:
        raise ValueError("low 與 high 必須為相同長度的非空序列")

    widths = []
    for a, b in zip(low, high):
        if b < a:
            raise ValueError("high 不可小於 low")
        widths.append((b - a) / steps_per_dim)

    total_points = steps_per_dim ** n
    if total_points > max_grid_points:
        raise OverflowError(
            f"維度 n={n}、每維切 {steps_per_dim} 格時，總網格點數高達 {total_points:.2e} "
            f"（超過上限 {max_grid_points}），黎曼網格法在高維會發生維度災難。"
        )

    dV = 1.0
    for w in widths:
        dV *= w


    acc = 0.0
    current = [0.0] * n

    def backtrack(dim: int) -> None:
        nonlocal acc
        if dim == n:
            acc += f(current)
            return
        a = low[dim]
        w = widths[dim]
        for i in range(steps_per_dim):
            current[dim] = a + (i + 0.5) * w
            backtrack(dim + 1)

    backtrack(0)
    return acc * dV


def mc_integral(
    f: Callable[[Sequence[float]], float],
    low: Sequence[float],
    high: Sequence[float],
    samples: int = 50000,
    seed: int | None = 42,
) -> float:
    """
    蒙地卡羅法計算 n 變數函數 f 在 [low, high] 的積分。
    n 為 low, high 的陣列長度。
    估計值 = 超矩形體積 * 平均函數值
    """
    n = len(low)
    if n != len(high) or n == 0:
        raise ValueError("low 與 high 必須為相同長度的非空序列")
    if samples <= 0:
        raise ValueError("samples 必須大於 0")

    volume = 1.0
    spans = []
    for a, b in zip(low, high):
        if b < a:
            raise ValueError("high 不可小於 low")
        span = b - a
        spans.append(span)
        volume *= span

    rng = random.Random(seed)
    total = 0.0
    for _ in range(samples):
        pt = [low[d] + spans[d] * rng.random() for d in range(n)]
        total += f(pt)

    return volume * (total / samples)


def sum_of_squares(x: Sequence[float]) -> float:
    """f(x) = x_1^2 + x_2^2 + ... + x_n^2"""
    return sum(val * val for val in x)


def analytic_sum_of_squares_integral_01(n: int) -> float:
    """
    解析解：∫_{[0,1]^n} (x_1^2 + ... + x_n^2) dx
    每一項 ∫_0^1 x_i^2 dx = 1/3，共有 n 項，故精確值為 n / 3。
    """
    return n / 3.0


def run_tests() -> None:
    print("=== 1. 數值方法：單變數微分與積分 ===")

    f1 = lambda x: x * x
    diff_val = num_diff_1d(f1, 3.0)
    int_val_1d = num_integrate_1d(f1, 0.0, 1.0, steps=10000)
    print(f"f(x)=x^2, f'(3) 數值解 = {diff_val:.6f} (精確解: 6.000000)")
    print(f"f(x)=x^2, ∫_0^1 f(x)dx 數值解 = {int_val_1d:.6f} (精確解: {1/3:.6f})\n")

    print("=== 2. 蒙地卡羅法：單變數積分 ===")
    mc_int_1d = mc_integrate_1d(f1, 0.0, 1.0, samples=100000, seed=42)
    print(f"f(x)=x^2, ∫_0^1 f(x)dx 蒙地卡羅解 = {mc_int_1d:.6f} (精確解: {1/3:.6f})\n")

    print("=== 3. 數值方法：n 變數微分（梯度）與積分（超體積） ===")

    g3 = lambda v: v[0] ** 2 + 2 * (v[1] ** 2) + 3 * (v[2] ** 2)
    grad_val = num_gradient_nd(g3, [1.0, 2.0, 3.0])
    vol_3d_num = num_hypervolume_nd([0.0, 0.0, 0.0], [2.0, 3.0, 4.0], steps_per_dim=10)
    print(f"g(x,y,z)=x^2+2y^2+3z^2, ∇g(1,2,3) = {[round(v, 5) for v in grad_val]} (精確解: [2, 8, 18])")
    print(f"[0,2]x[0,3]x[0,4] 超體積數值解 = {vol_3d_num:.6f} (精確解: 24.000000)\n")

    print("=== 4. 蒙地卡羅法：n 變數積分（超體積） ===")
s
    in_unit_ball_3d = lambda v: (v[0] ** 2 + v[1] ** 2 + v[2] ** 2) <= 1.0
    ball_vol_mc = mc_hypervolume_nd(
        [-1.0, -1.0, -1.0],
        [1.0, 1.0, 1.0],
        inside_fn=in_unit_ball_3d,
        samples=300000,
        seed=42,
    )
    box_vol_mc = mc_hypervolume_nd([0.0, 0.0, 0.0], [2.0, 3.0, 4.0], samples=10000, seed=42)
    print(f"3D 單位球體積蒙地卡羅解 = {ball_vol_mc:.6f} (精確解: {4/3 * math.pi:.6f})")
    print(f"[0,2]x[0,3]x[0,4] 超體積蒙地卡羅解 = {box_vol_mc:.6f} (精確解: 24.000000)\n")

    print("=== 5. 黎曼積分法 integral(f, low, high) for f(x) = x_1^2 + ... + x_n^2, [0, 1]^n ===")
    for n in [1, 2, 5, 100]:
        low = [0.0] * n
        high = [1.0] * n
        exact = analytic_sum_of_squares_integral_01(n)
        # 依維度選擇每維切分數，避免 5 維或 100 維網格爆炸
        steps = 200 if n == 1 else (50 if n == 2 else (6 if n == 5 else 2))
        try:
            riemann_val = integral(sum_of_squares, low, high, steps_per_dim=steps)
            print(
                f"n={n:3d} 維 (每維 {steps} 格): 黎曼積分 = {riemann_val:.6f} | 解析解 = {exact:.6f}"
            )
        except OverflowError as exc:
            print(f"n={n:3d} 維: {exc} | 解析解 = {exact:.6f}")
    print()

    print("=== 6. 蒙地卡羅法 mc_integral(f, low, high) for f(x) = x_1^2 + ... + x_n^2, [0, 1]^n ===")
    for n in [1, 2, 5, 100]:
        low = [0.0] * n
        high = [1.0] * n
        exact = analytic_sum_of_squares_integral_01(n)
        mc_val = mc_integral(sum_of_squares, low, high, samples=50000, seed=42)
        print(
            f"n={n:3d} 維 (50,000 樣本): 蒙地卡羅積分 = {mc_val:.6f} | 解析解 = {exact:.6f}"
        )


if __name__ == "__main__":
    run_tests()