def compute_per_person(assignments, items, subtotal, extras, total):
    people_totals = {}
    for idx, person in assignments.items():
        if person is None or person == "-":
            continue
        people_totals.setdefault(person, 0.0)
        people_totals[person] += items[idx]["total_price"]
    ratios = {p: (v / subtotal if subtotal > 0 else 0.0) for p, v in people_totals.items()}
    extras_total = sum(extras.values()) if extras else max(total - subtotal, 0.0)
    per_person_extras = {p: extras_total * ratios[p] for p in ratios.keys()}
    final = {p: people_totals.get(p, 0.0) + per_person_extras.get(p, 0.0) for p in people_totals.keys()}
    return people_totals, per_person_extras, final

def compute_per_person_qty(assign_qty, items, subtotal, extras, total):
    people_item_subtotal = {}
    for idx, per_person in assign_qty.items():
        unit_price = items[idx]["unit_price"]
        for person, qty in per_person.items():
            if qty is None or qty <= 0:
                continue
            people_item_subtotal.setdefault(person, 0.0)
            people_item_subtotal[person] += float(qty) * float(unit_price)
    base_subtotal = subtotal if subtotal is not None else sum(i["total_price"] for i in items)
    extras_total = sum(extras.values()) if extras else max(float(total) - float(base_subtotal), 0.0)
    ratios = {p: (v / base_subtotal if base_subtotal > 0 else 0.0) for p, v in people_item_subtotal.items()}
    per_person_extras = {p: extras_total * r for p, r in ratios.items()}
    final = {p: people_item_subtotal.get(p, 0.0) + per_person_extras.get(p, 0.0) for p in people_item_subtotal.keys()}
    return people_item_subtotal, per_person_extras, final