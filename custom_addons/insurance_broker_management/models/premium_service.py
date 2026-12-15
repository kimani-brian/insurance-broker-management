"""Pure premium/commission computation (architecture.md §6.1).

No ORM writes here: inputs are plain numbers, outputs are plain dicts.
Golden vector (Birthmark demo, CIC/MPC 3697, RENEWAL):
    basic 48300 -> Training Levy (0.2%) 97.00, PHCF (0.25%) 121.00,
    stamp duty 0 on renewal -> Due Premium 48518.00
    Net Premium = Due - commission(basic x rate)   [rate is data, e.g. 9.5% -> 43930]
"""
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

TRAINING_LEVY_RATE = Decimal("0.002")   # 0.2% (PRD BR-2)
PHCF_RATE = Decimal("0.0025")           # 0.25% (PRD BR-2)
COMMISSION_WHT_RATE = Decimal("0.05")   # 5% of commission (PRD BR-3)
STAMP_DUTY_NEW = Decimal("40")          # new business only (PRD BR-13), amount to confirm at probe


def _money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _whole_up(value):
    # Levies and WHT round half-up to whole KES (video: 12.5 -> 13, 22.5 -> 23, 192.5 -> 193)
    return Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _whole(value):
    # Birthmark rounds statutory levies/commission to whole KES
    # (96.60 -> 97, 120.75 -> 121, 4588.50 -> 4588 half-even; golden vector).
    return Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)


def price_premium(basic_premium, trans_type="new", other_charges=0,
                  policy_charges=0, broker_discount=0, commission_rate=0,
                  training_levy_rate=None, phcf_rate=None, stamp_duty=None,
                  wht_rate=None, charge_stamp_duty=None):
    """Return premium breakdown dict (all Decimal, 2dp).

    trans_type: 'new' | 'renewal' | 'endorsement'
    commission_rate: percent, e.g. 10.0 for 10%
    """
    levy_rate = TRAINING_LEVY_RATE if training_levy_rate is None else Decimal(str(training_levy_rate)) / 100
    phcf_pct = PHCF_RATE if phcf_rate is None else Decimal(str(phcf_rate)) / 100
    stamp_amt = STAMP_DUTY_NEW if stamp_duty is None else Decimal(str(stamp_duty))
    wht_pct = COMMISSION_WHT_RATE if wht_rate is None else Decimal(str(wht_rate)) / 100
    basic = _money(basic_premium)
    training = _whole_up(basic * levy_rate)
    phcf = _whole_up(basic * phcf_pct)
    if charge_stamp_duty is None:
        charge_stamp_duty = trans_type == "new"
    stamp = _money(stamp_amt) if charge_stamp_duty else Decimal("0.00")
    other = _money(other_charges)
    policy_ch = _money(policy_charges)
    discount = _money(broker_discount)
    due = basic + training + phcf + stamp + other + policy_ch - discount
    commission = _whole(basic * Decimal(str(commission_rate)) / Decimal("100"))
    wht = _whole_up(commission * wht_pct)
    net = due - commission
    return {
        "basic_premium": basic,
        "training_levy": training,
        "phcf": phcf,
        "stamp_duty": stamp,
        "other_charges": other,
        "policy_charges": policy_ch,
        "broker_discount": discount,
        "due_premium": _money(due),
        "commission_rate": Decimal(str(commission_rate)),
        "commission_amount": commission,
        "commission_wht": wht,
        "net_commission": _money(commission - wht),
        "net_premium": _money(net),
    }
