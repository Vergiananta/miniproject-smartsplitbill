import json

def try_json(text: str):
    s = text.strip()
    first = s.find("{")
    last = s.rfind("}")
    if first != -1 and last != -1 and last > first:
        s = s[first:last+1]
    try:
        return json.loads(s)
    except:
        return {"raw": text}

def _to_float(v):
    if v is None:
        return None
    try:
        return float(str(v).replace(",", "").replace("$", ""))
    except:
        return None

def normalize_items(data):
    items = []
    subtotal = None
    total = None
    extras = {}

    if isinstance(data, dict):
        for k in ["total", "TOTAL", "Total"]:
            if k in data and isinstance(data[k], dict):
                for tk in ["total_price", "grand_total", "sum_total", "amount"]:
                    if tk in data[k]:
                        tv = _to_float(data[k].get(tk))
                        if tv is not None:
                            total = tv
        for k in ["total", "grand_total", "total_price", "sum_total"]:
            if k in data:
                tv = _to_float(data.get(k))
                if tv is not None:
                    total = tv
        for k in ["sub_total", "subtotal", "pre_total", "Sub Total", "subTotal", "SubTotal"]:
            if k in data:
                sv = _to_float(data.get(k))
                if sv is not None:
                    subtotal = sv
        for k in ["tax", "service", "service_charge", "tip", "fees", "discount", "ppn", "vat", "svc"]:
            if k in data:
                ev = _to_float(data.get(k))
                if ev is not None:
                    extras[k] = ev
        for k in ["items", "item_list", "lines", "menu"]:
            if k in data and isinstance(data[k], list):
                for it in data[k]:
                    name = str(it.get("item") or it.get("name") or it.get("desc") or it.get("nm") or "").strip() or "Item"
                    qty = it.get("qty") or it.get("quantity") or it.get("cnt") or 1
                    try:
                        qty = float(str(qty).replace(",", ""))
                    except:
                        qty = 1.0
                    unit = _to_float(it.get("price") or it.get("unit_price") or it.get("unitprice"))
                    total_line = _to_float(it.get("total_price") or it.get("line_total") or it.get("price"))
                    if total_line is None and unit is not None:
                        total_line = unit * qty
                    items.append({
                        "name": name,
                        "qty": qty,
                        "unit_price": unit if unit is not None else 0.0,
                        "total_price": total_line if total_line is not None else 0.0,
                    })
        if not items:
            for v in list(data.values()):
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    for it in v:
                        name = str(it.get("item") or it.get("name") or it.get("desc") or it.get("nm") or "").strip() or "Item"
                        qty = it.get("qty") or it.get("quantity") or it.get("cnt") or 1
                        try:
                            qty = float(str(qty).replace(",", ""))
                        except:
                            qty = 1.0
                        unit = _to_float(it.get("price") or it.get("unit_price") or it.get("unitprice"))
                        total_line = _to_float(it.get("total_price") or it.get("line_total") or it.get("price"))
                        if unit is None and total_line is not None and qty:
                            unit = total_line / qty
                        if unit is None and total_line is None:
                            continue
                        items.append({
                            "name": name,
                            "qty": qty,
                            "unit_price": unit if unit is not None else 0.0,
                            "total_price": total_line if total_line is not None else (unit or 0.0) * qty,
                        })

    if subtotal is None:
        subtotal = sum(i["total_price"] for i in items)
    extras_total = sum(extras.values()) if extras else 0.0
    if total is None:
        total = subtotal + extras_total

    return items, subtotal, extras, total