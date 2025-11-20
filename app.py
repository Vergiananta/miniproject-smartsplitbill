import os
import io
import time
import base64
import streamlit as st
import pandas as pd
from PIL import Image
from dotenv import load_dotenv
from services.donut_local import donut_local_extract
from core.normalize import try_json, normalize_items
from core.split import compute_per_person, compute_per_person_qty
from utils.formatting import format_idr, to_float_series, safe_items_df
import requests

load_dotenv()

HF_TOKEN = os.getenv("HUGGINGFACE_API_KEY")

st.set_page_config(page_title="Smart Split Bill", page_icon="🧾", layout="wide")

def openai_extract(image_bytes: bytes, timeout: int = 60) -> str:
    if not OPENAI_TOKEN:
        raise RuntimeError("Missing OPENAI_API_KEY")
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_TOKEN}", "Content-Type": "application/json"}
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = (
        "Keluarkan JSON ketat dengan skema: {items:[{name,qty,unit_price,total_price}], subtotal, taxes:{}, total}. "
        "Gunakan angka desimal, tanpa simbol mata uang."
    )
    payload = {
        "model": "gpt-4o-mini",
        "temperature": 0,
        "messages": [
            {"role": "system", "content": "Anda adalah parser nota yang hanya mengembalikan JSON valid."},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            },
        ],
    }
    r = requests.post(url, headers=headers, json=payload, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    return data["choices"][0]["message"]["content"]

st.title("Smart Split Bill")
st.caption("Upload nota → ekstraksi → assign peserta → laporan")

 

step = st.session_state.get("step", 1)

if step == 1:
    st.subheader("Upload & Ekstraksi (Image 1)")
    uploaded = st.file_uploader("Upload gambar nota (JPG/PNG)", type=["jpg", "jpeg", "png"], key="uploader")
    run = None
    # use_sample = st.button("Gunakan contoh nota (assert/receipt1.jpg)")

    if uploaded:
        b = uploaded.read()
        run = st.button("Baca Nota")
        img = Image.open(io.BytesIO(b)).convert("RGB")
        st.image(img, caption="Nota diunggah", use_column_width=True)
        st.session_state["image_bytes"] = b
    # if use_sample:
    #     try:
    #         sample_path = os.path.join("assert", "receipt1.jpg")
    #         with open(sample_path, "rb") as f:
    #             b = f.read()
    #         img = Image.open(io.BytesIO(b)).convert("RGB")
    #         st.image(img, caption=f"Contoh: {sample_path}", use_column_width=True)
    #         st.session_state["image_bytes"] = b
    #         t0 = time.time()
    #         text = donut_local_extract(img)
    #         t1 = time.time()
    #         st.success(f"Waktu inference: {t1 - t0:.2f} detik")
    #         parsed = try_json(text)
    #         items, subtotal, extras, total = normalize_items(parsed)
    #         st.session_state["extracted"] = {"items": items, "subtotal": subtotal, "extras": extras, "total": total}
    #     except Exception as e:
    #         st.error(str(e))

    if run and uploaded:
        img_bytes = st.session_state.get("image_bytes")
        t0 = time.time()
        text = donut_local_extract(Image.open(io.BytesIO(img_bytes)).convert("RGB"))
        t1 = time.time()
        st.success(f"Waktu inference: {t1 - t0:.2f} detik")
        parsed = try_json(text)
        items, subtotal, extras, total = normalize_items(parsed)
        st.session_state["extracted"] = {"items": items, "subtotal": subtotal, "extras": extras, "total": total}

extracted = st.session_state.get("extracted")
if step == 1 and extracted:
    st.subheader("Your receipt data")
    df = safe_items_df(extracted["items"]) 
    df_show = df.copy()
    df_show["total_price"] = df_show["total_price"].apply(format_idr)
    df_show["unit_price"] = df_show["unit_price"].apply(format_idr)
    st.table(df_show[["name", "qty", "unit_price", "total_price"]])
    st.markdown(f"Subtotal: {format_idr(extracted['subtotal'])}")
    extras_total = float(sum(extracted["extras"].values()) if extracted["extras"] else max(extracted["total"] - extracted["subtotal"], 0.0))
    st.markdown(f"Total: {format_idr(extracted['subtotal'] + extras_total)}")
    with st.expander("Debug JSON"):
        st.write(st.session_state.get("extracted"))
    if st.button("Next → Assign Participants"):
        st.session_state["step"] = 2
        st.rerun()

if step == 2 and extracted:
    st.subheader("Assign Participants")
    names_text = st.text_input("Nama peserta, pisahkan dengan koma", value=st.session_state.get("participants_input", "Ana,Ali"))
    participants = [n.strip() for n in names_text.split(",") if n.strip()]
    st.session_state["participants_input"] = names_text

    df = safe_items_df(extracted["items"]) 
    subtotal_input = float(extracted["subtotal"])
    extras_total_default = float(sum(extracted["extras"].values()) if extracted["extras"] else max(extracted["total"] - extracted["subtotal"], 0.0))
    extras_total_input = st.number_input("Total biaya tambahan (tax/service/tip)", value=extras_total_default, step=0.01)
    total_input = float(extracted["subtotal"] + extras_total_input)

    assign_qty = st.session_state.get("assign_qty", {})
    for i in range(len(df)):
        item_name = str(df.at[i, "name"]) 
        item_qty = float(df.at[i, "qty"] or 1.0)
        unit_price = float(df.at[i, "unit_price"] or 0.0)
        with st.expander(f"{item_name} • qty {item_qty} • unit {format_idr(unit_price)}"):
            per_person = assign_qty.get(i, {})
            for p in participants:
                cur = float(per_person.get(p, 0.0))
                newv = st.number_input(f"{p}", min_value=0.0, step=1.0, value=cur, key=f"item_{i}_person_{p}")
                per_person[p] = newv
            assign_qty[i] = per_person
            sum_assigned = sum(per_person.values())
            if sum_assigned < item_qty:
                st.warning(f"Unassigned: {item_qty - sum_assigned:.0f}")
            if sum_assigned > item_qty:
                st.error(f"Exceeding order by: {sum_assigned - item_qty:.0f}")
    st.session_state["assign_qty"] = assign_qty

    issues_unassigned = []
    issues_exceed = []
    for i in range(len(df)):
        item_qty = float(df.at[i, "qty"] or 1.0)
        s = sum(assign_qty.get(i, {}).values())
        if s < item_qty:
            issues_unassigned.append(f"{df.at[i,'name']} ({int(item_qty - s)})")
        if s > item_qty:
            issues_exceed.append(f"{df.at[i,'name']} ({int(s - item_qty)})")
    if issues_unassigned:
        st.warning("Some items not assigned yet: " + ", ".join(issues_unassigned))
    if issues_exceed:
        st.error("Some items assigned more than receipt: " + ", ".join(issues_exceed))

    can_next = not issues_unassigned and not issues_exceed and len(participants) > 0
    cols = st.columns([1,1,1])
    with cols[0]:
        if st.button("← Back"):
            st.session_state["step"] = 1
            st.rerun()
    with cols[2]:
        if st.button("Submit → Report", disabled=not can_next):
            st.session_state["participants"] = participants
            st.session_state["extras_total_input"] = extras_total_input
            st.session_state["subtotal_input"] = subtotal_input
            st.session_state["total_input"] = total_input
            st.session_state["step"] = 3
            st.rerun()

if step == 3 and extracted:
    st.subheader("Report")
    df = safe_items_df(extracted["items"]) 
    participants = st.session_state.get("participants", [])
    assign_qty = st.session_state.get("assign_qty", {})
    subtotal_input = st.session_state.get("subtotal_input", float(extracted["subtotal"]))
    total_input = st.session_state.get("total_input", float(extracted["total"]))
    extras_total_input = st.session_state.get("extras_total_input", max(total_input - subtotal_input, 0.0))
    items_list = []
    for _, row in df.iterrows():
        items_list.append({
            "name": str(row.get("name", "Item")),
            "qty": float(row.get("qty", 1.0) or 1.0),
            "unit_price": float(row.get("unit_price", 0.0) or 0.0),
            "total_price": float(row.get("total_price", 0.0) or 0.0),
        })
    people_items, people_extras, people_final = compute_per_person_qty(assign_qty, items_list, subtotal_input, {}, subtotal_input + extras_total_input)

    for p in participants:
        st.markdown(f"**{p}** — Total: {format_idr(people_final.get(p,0.0))}")
        rows = []
        for i in range(len(items_list)):
            qty_assigned = assign_qty.get(i, {}).get(p, 0.0)
            if qty_assigned and qty_assigned > 0:
                unit = items_list[i]["unit_price"]
                rows.append({
                    "Name": items_list[i]["name"],
                    "Count": int(qty_assigned),
                    "Unit price": format_idr(unit),
                    "Total": format_idr(unit * qty_assigned),
                })
        if rows:
            st.table(pd.DataFrame(rows))
        st.markdown(f"Subtotal: {format_idr(people_items.get(p,0.0))}")
        st.markdown(f"Others*: {format_idr(people_extras.get(p,0.0))}")
        st.caption("*tax, services, discount, etc.")

    sum_people = sum(people_final.values())
    st.markdown(f"Jumlah semua orang: {format_idr(sum_people)}")
    if abs(sum_people - (subtotal_input + extras_total_input)) < 0.01:
        st.success("Valid: jumlah semua orang sama dengan grand total bill.")
    else:
        st.error("Tidak valid: jumlah semua orang belum sama dengan grand total.")
    if st.button("← Back"):
        st.session_state["step"] = 2
        st.rerun()