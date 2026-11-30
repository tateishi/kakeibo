import re
from dataclasses import dataclass


@dataclass
class DepositState:
    bank: str = "ソニー銀行"
    currency: str = "AUD"
    num: str | None = None
    rate: str | None = None


HEADER_RE = re.compile(r"^(\d{4}[-/]\d{2}[-/]\d{2})\s*(\*?)\s*(.*)$")

START_RE = re.compile(r"AUD定期預金(\d+)\s+開始")

RATE_RE = re.compile(r";\s*([0-9.]+)%")


def is_aud_transaction(header: str, body: list[str]) -> bool:
    text = "\n".join([header, *body])

    return any(
        key in text
        for key in (
            "AUD定期",
            "ソニー銀行AUD定期",
            "ソニー銀行AUD預金",
            "ソニー銀行AUD投資信託",
            "AUD",
        )
    )


def has_meta(lines: list[str], key: str) -> bool:
    prefix = f"; {key}:"

    return any(line.lstrip().startswith(prefix) for line in lines)


AUD_TERM = "資産:預金:ソニー銀行AUD定期"
AUD_CASH = "資産:預金:ソニー銀行AUD預金"


def classify_payee(txn: list[str]) -> str | None:
    """
    AUD定期取引の種別を判定する

    戻り値:
        "預入"
        "解約"
        "利息"
        "配当"
        None
    """

    header = txn[0]
    posting = txn[1:]

    if not any("AUD" in line for line in posting):
        return None

    if "開始" in header:
        return "預入"

    if "利息" in header:
        return "利息"

    if any("受取利息" in line for line in posting):
        return "利息"

    if "配当" in header:
        return "配当"

    if any("受取配当" in line for line in posting):
        return "配当"

    if "解約" in header:
        return "解約"

    return None


def fmt(text: str) -> str:
    state = DepositState()
    out = []

    txn = []

    def flush():
        nonlocal txn

        if not txn:
            return

        header = txn[0]

        m = HEADER_RE.match(header)

        if not m:
            out.extend(txn)
            txn = []
            return

        #
        # 状態更新
        #

        date = m.group(1)
        flag = m.group(2)
        payee = m.group(3)

        m = START_RE.search(payee)
        if m:
            state.num = m.group(1)

        m = RATE_RE.search(header)
        if m:
            state.rate = m.group(1)

        classified_payee = classify_payee(txn)
        if classified_payee is not None:
            payee = classified_payee

        #
        # メタデータ付与対象
        #

        add_meta = is_aud_transaction(header, txn[1:]) and state.num is not None

        if add_meta:
            if payee is not None:
                if flag is None or flag == "":
                    header = f"{date} {payee}"
                else:
                    header = f"{date} {flag} {payee}"
            else:
                if flag is None or flag == "":
                    header = f"{date}"
                else:
                    header = f"{date} {flag}"

        out.append(header)

        if add_meta:
            if not has_meta(txn, "bank"):
                out.append(f"    ; bank: {state.bank}")

            if state.currency and not has_meta(txn, "currency"):
                out.append(f"    ; currency: {state.currency}")

            if state.num and not has_meta(txn, "num"):
                out.append(f"    ; num: {state.num}")

            if state.rate and not has_meta(txn, "rate"):
                out.append(f"    ; rate: {state.rate}")

        out.extend(txn[1:])
        txn = []

    for line in text.splitlines():
        if HEADER_RE.match(line):
            flush()

        txn.append(line)

    flush()

    return "\n".join(out) + "\n"


__all__ = [
    "fmt",
]
