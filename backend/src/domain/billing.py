"""封账出账的纯计算：同一冷档页只计一次实存字节，按批次归属人整字节均摊。"""

# 冷档页键：(line_id, sample_pitch_mm, digest)
PageKey = tuple[str, int, str]


def split_page(stored_bytes: int, owners: set[str]) -> dict[str, int]:
    """把一页的实存字节均摊给引用它的批次归属人。

    同一归属人无论用多少批次引用该页都只占一份。余数按归属人排序
    依次多分一字节，保证各人整字节合计恒等于该页实存字节。
    """
    if not owners:
        raise ValueError("冷档页至少需要一个批次归属人")
    if stored_bytes < 0:
        raise ValueError("实存字节不能为负")
    ordered = sorted(owners)
    base, remainder = divmod(stored_bytes, len(ordered))
    return {
        owner: base + (1 if index < remainder else 0)
        for index, owner in enumerate(ordered)
    }


def allocate(pages: dict[PageKey, tuple[int, set[str]]]) -> tuple[dict[str, int], int]:
    """汇总一期账单。

    pages 把冷档页键映射到 (实存字节, 归属人集合)。同一页在本期只计一次。
    返回 (归属人 -> 分摊整字节, 本期实存总字节)，且各人分摊合计等于总字节。
    """
    shares: dict[str, int] = {}
    total = 0
    for key in sorted(pages):
        stored_bytes, owners = pages[key]
        total += stored_bytes
        for owner, amount in split_page(stored_bytes, owners).items():
            shares[owner] = shares.get(owner, 0) + amount
    return shares, total
