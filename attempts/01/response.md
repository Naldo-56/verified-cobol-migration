```python
import os

# Faithful translation of LOANCALC (GnuCOBOL semantics):
#  - LINE SEQUENTIAL input: records end at LF (CR LF also accepted), short
#    records are space-padded to 41 bytes, long records are truncated.
#  - LINE SEQUENTIAL output: trailing spaces trimmed, LF terminated.
#  - Fixed-point arithmetic emulated with scaled integers; truncation or
#    ROUNDED (half away from zero) applied exactly as each COBOL target
#    field would; unsigned targets receive the absolute value; high-order
#    digits beyond the PIC size are dropped.

REC_LEN = 41
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def qdiv(num, den, rounded):
    """num/den (den > 0) truncated or rounded half away from zero."""
    sign = -1 if num < 0 else 1
    a = abs(num)
    if rounded:
        q = (2 * a + den) // (2 * den)
    else:
        q = a // den
    return sign * q


def fit(v, digits, signed):
    """Store a scaled integer into a field of the given digit count."""
    sign = -1 if v < 0 else 1
    a = abs(v) % (10 ** digits)
    return sign * a if signed else a


def last_day(y, m):
    d = DAYS[m - 1]
    if m == 2 and y % 4 == 0 and (y % 100 != 0 or y % 400 == 0):
        d = 29
    return d


def isnum(b):
    return len(b) > 0 and b.isdigit()


def read_records(path):
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    n = len(data)
    while pos < n:
        idx = data.find(b"\n", pos)
        if idx < 0:
            line = data[pos:]
            pos = n
        else:
            line = data[pos:idx]
            pos = idx + 1
            if line.endswith(b"\r"):
                line = line[:-1]
        line = line[:REC_LEN]
        if len(line) < REC_LEN:
            line = line + b" " * (REC_LEN - len(line))
        yield line


def num(v, width):
    return str(abs(v) % (10 ** width)).zfill(width).encode("ascii")


def write_rec(out, rec):
    rec = rec[:80]
    if len(rec) < 80:
        rec = rec + b" " * (80 - len(rec))
    out.write(rec.rstrip(b" ") + b"\n")


def main():
    in_path = os.environ["LOANIN"]
    out_path = os.environ["LOANOUT"]
    records = read_records(in_path)
    fin = open(in_path, "rb")  # mirror OPEN order: input must exist first
    fin.close()
    with open(out_path, "wb") as out:
        for rec in records:
            ln_id = rec[0:6]
            f_amt = rec[6:17]
            f_rate = rec[17:23]
            f_term = rec[23:26]
            f_defer = rec[26:28]
            f_ins = rec[28:33]
            f_start = rec[33:41]

            status = 0
            if not (isnum(f_amt) and isnum(f_rate) and isnum(f_term)
                    and isnum(f_defer) and isnum(f_ins) and isnum(f_start)):
                status = 10
            else:
                amount = int(f_amt)      # scale 2
                rate = int(f_rate)       # scale 4
                term = int(f_term)
                defer = int(f_defer)
                ins_rate = int(f_ins)    # scale 4
                sy = int(f_start[0:4])
                sm = int(f_start[4:6])
                sd = int(f_start[6:8])
                if amount < 10000 or amount > 500000000:
                    status = 20
                elif rate > 200000 or ins_rate > 50000:
                    status = 25
                elif term < 1 or term > 360:
                    status = 30
                elif not (defer < term):
                    status = 40
                elif sy < 1950 or sy > 2099 or sm < 1 or sm > 12:
                    status = 50
                else:
                    if sd < 1 or sd > last_day(sy, sm):
                        status = 50

            payment = 0
            insurance = 0
            tot_int = 0
            tot_ins = 0
            tot_paid = 0
            details = []

            if status == 0:
                # 3000-COMPUTE-PAYMENT
                mr = fit(qdiv(rate * 10000, 1200, False), 9, False)  # scale 8
                amort = fit(term - defer, 3, False)
                if mr == 0:
                    payment = fit(qdiv(amount, amort, True), 11, False)
                else:
                    factor = 10 ** 9  # scale 9
                    for _ in range(amort):
                        factor = fit(
                            qdiv(factor * (10 ** 8 + mr), 10 ** 8, False),
                            15, False)
                    den = (10 ** 8) * (factor - 10 ** 9)
                    payment = fit(qdiv(amount * mr * factor, den, True),
                                  11, False)
                insurance = fit(qdiv(amount * ins_rate, 12000000, True),
                                9, False)

                # 4000-SCHEDULE (single computation serves both passes)
                bal = fit(amount, 11, True)
                y, m = sy, sm
                for n in range(1, term + 1):
                    m += 1
                    if m > 12:
                        m = 1
                        y = fit(y + 1, 4, False)
                    ld = last_day(y, m)
                    d = ld if sd > ld else sd
                    interest = fit(qdiv(bal * mr, 10 ** 8, True), 11, False)
                    if n <= defer:
                        prin = 0
                    elif n == term:
                        prin = bal
                    else:
                        prin = fit(payment - interest, 11, True)
                        if prin > bal:
                            prin = bal
                    bal = fit(bal - prin, 11, True)

                    tot_int = fit(tot_int + interest, 11, False)
                    tot_ins = fit(tot_ins + insurance, 11, False)
                    tot_paid = fit(tot_paid + interest + prin + insurance,
                                   12, False)

                    details.append(
                        b"D" + ln_id + num(n, 3)
                        + num(y, 4) + num(m, 2) + num(d, 2)
                        + num(interest, 11) + num(prin, 11)
                        + num(insurance, 9) + num(bal, 11))

            head = (b"H" + ln_id + num(status, 2) + num(payment, 11)
                    + num(insurance, 9) + num(tot_int, 11)
                    + num(tot_ins, 11) + num(tot_paid, 12))
            write_rec(out, head)
            for drec in details:
                write_rec(out, drec)


if __name__ == "__main__":
    main()
```