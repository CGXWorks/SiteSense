"""
Dataset ingestion, column mapping, validation, and database import router.
Supports both project-level tracking datasets and daily block/floor progress logs.
"""
import io
import os
from uuid import uuid4
from datetime import datetime, timezone
from typing import Dict, List, Any
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.dependencies import get_current_user, require_admin
from backend.models_db import UploadedDataset, ImportedRecord, User
from backend.schemas import UploadPreview, ColumnMappingRequest, ImportRequest, ImportResponse

router = APIRouter(tags=["Data Ingestion"])

# In-memory storage for active upload sessions: {upload_id: {"df": pd.DataFrame, "filename": str}}
upload_sessions: Dict[str, Dict[str, Any]] = {}

SCHEMA_FIELDS = {
    'project_name': [
        'project_name', 'projectname', 'project_title', 'project', 'title', 'name',
        'block_id', 'block', 'building', 'structure', 'site_name', 'facility'
    ],
    'location': [
        'site_location', 'location', 'site', 'city', 'address',
        'floor_no', 'floor', 'zone', 'area'
    ],
    'planned_progress': [
        'planned_progress_pct', 'planned_progress', 'target_progress', 'planned',
        'plan_pct', 'planned_pct', 'target', 'plan', 'previous_progress', 'baseline_progress'
    ],
    'actual_progress': [
        'actual_progress_pct', 'actual_progress', 'current_progress_pct', 'current_progress',
        'progress_pct', 'actual', 'current', 'progress', 'completion'
    ],
    'workforce_total': [
        'total_workers', 'workers_total', 'workforce_total', 'total_workforce',
        'headcount', 'workers_planned', 'target_workers', 'staff_count'
    ],
    'workforce_available': [
        'available_workers', 'workers_available', 'workforce_available', 'available_workforce',
        'workers_present', 'workers', 'active_workers', 'manpower', 'daily_workers'
    ],
    'equipment_availability': [
        'equipment_status_pct', 'equipment_availability', 'equipment_status', 'equipment_pct',
        'equipment_count', 'machinery_count', 'equipment', 'machinery', 'equipment_available'
    ],
    'material_availability': [
        'materials_status_pct', 'material_availability', 'material_status', 'materials',
        'material', 'cement_used', 'steel_used', 'bricks_used', 'supply', 'material_supply'
    ],
    'weather_condition': [
        'weather_condition', 'weather_status', 'weather_factor', 'weather_index', 'weather', 'climate'
    ],
    'delay_days': [
        'expected_delay_days', 'delay_days', 'days_delayed', 'expected_delay', 'delay_expected',
        'delay', 'schedule_variance', 'delay_in_days'
    ],
}


def suggest_mapping(columns: List[str]) -> Dict[str, str]:
    """
    Intelligently map uploaded columns to SiteSense canonical fields using multi-pass matching.
    Returns: {uploaded_column_name: canonical_field_name or 'ignore'}
    """
    result = {}
    assigned_fields = set()
    assigned_cols = set()
    clean_cols = {c: c.lower().strip().replace(' ', '_').replace('-', '_') for c in columns}

    # Pass 1: Exact matches against synonyms
    for field, synonyms in SCHEMA_FIELDS.items():
        if field in assigned_fields:
            continue
        for s in synonyms:
            for orig_col, c_clean in clean_cols.items():
                if orig_col in assigned_cols:
                    continue
                if c_clean == s:
                    result[orig_col] = field
                    assigned_fields.add(field)
                    assigned_cols.add(orig_col)
                    break
            if field in assigned_fields:
                break

    # Pass 2: Prefix, Suffix, or Word boundary matches
    for field, synonyms in SCHEMA_FIELDS.items():
        if field in assigned_fields:
            continue
        for s in synonyms:
            for orig_col, c_clean in clean_cols.items():
                if orig_col in assigned_cols:
                    continue
                if c_clean.startswith(s + '_') or c_clean.endswith('_' + s) or f'_{s}_' in c_clean:
                    result[orig_col] = field
                    assigned_fields.add(field)
                    assigned_cols.add(orig_col)
                    break
            if field in assigned_fields:
                break

    # Pass 3: Substring fallback with length guard
    for field, synonyms in SCHEMA_FIELDS.items():
        if field in assigned_fields:
            continue
        for s in sorted(synonyms, key=len, reverse=True):
            if len(s) < 4:
                continue
            for orig_col, c_clean in clean_cols.items():
                if orig_col in assigned_cols:
                    continue
                if s in c_clean or c_clean in s:
                    result[orig_col] = field
                    assigned_fields.add(field)
                    assigned_cols.add(orig_col)
                    break
            if field in assigned_fields:
                break

    for col in columns:
        if col not in result:
            result[col] = 'ignore'

    return result


def normalize_mapping_dict(raw_mappings: dict, df_columns: List[str]) -> Dict[str, str]:
    """
    Normalize incoming mapping dictionary to {uploaded_column: internal_field}.
    Gracefully handles both {col: field} and {field: col} formats.
    """
    normalized = {}
    canonical_keys = set(SCHEMA_FIELDS.keys())
    df_col_set = set(df_columns)

    for k, v in raw_mappings.items():
        if not v or v == "ignore":
            continue
        # Case A: {internal_field: uploaded_column}
        if k in canonical_keys and v in df_col_set:
            normalized[v] = k
        # Case B: {uploaded_column: internal_field}
        elif k in df_col_set and v in canonical_keys:
            normalized[k] = v
        # Case C: generic fallback if uploaded col is recognized
        elif k in df_col_set:
            normalized[k] = v

    return normalized


@router.post("/upload", response_model=UploadPreview)
async def upload_file(file: UploadFile = File(...), _admin: User = Depends(require_admin)):
    """Upload CSV or Excel file for dataset ingestion preview and mapping."""
    filename = file.filename or "upload.csv"
    contents = await file.read()

    try:
        if filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    upload_id = str(uuid4())
    upload_sessions[upload_id] = {
        "df": df,
        "filename": filename,
        "created_at": datetime.now(timezone.utc)
    }

    cols = [str(c) for c in df.columns]
    preview_rows = df.head(5).fillna("").to_dict(orient="records")
    null_counts = {str(k): int(v) for k, v in df.isnull().sum().to_dict().items()}
    mappings = suggest_mapping(cols)

    return UploadPreview(
        upload_id=upload_id,
        filename=filename,
        row_count=len(df),
        columns=cols,
        preview=preview_rows,
        null_counts=null_counts,
        suggested_mappings=mappings,
    )


@router.post("/validate")
def validate_mapping(request: ColumnMappingRequest, _admin: User = Depends(require_admin)):
    """Validate mapped columns, required fields, and data types before import."""
    upload_id = request.get_upload_id()
    session_data = upload_sessions.get(upload_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Upload session expired or invalid ID.")

    df: pd.DataFrame = session_data["df"]
    raw_mappings = request.get_mappings()
    col_to_field = normalize_mapping_dict(raw_mappings, [str(c) for c in df.columns])
    mapped_fields = {field: col for col, field in col_to_field.items()}

    errors = []
    warnings = []

    # If project_name is not mapped, check if block_id or name exists in raw columns
    if "project_name" not in mapped_fields:
        for c in df.columns:
            if str(c).lower().strip() in ['block_id', 'block', 'project_name', 'name']:
                col_to_field[c] = 'project_name'
                mapped_fields['project_name'] = c
                break

    if "project_name" not in mapped_fields:
        errors.append("Required field 'project_name' is not mapped to any column.")

    valid_rows = 0
    invalid_rows = 0

    name_col = mapped_fields.get("project_name")
    for idx, row in df.iterrows():
        row_errors = []
        if name_col and pd.isna(row.get(name_col)):
            row_errors.append(f"Row {idx+1}: missing project identifier")

        if row_errors:
            invalid_rows += 1
            if len(errors) < 10:
                errors.extend(row_errors)
        else:
            valid_rows += 1

    return {
        "upload_id": upload_id,
        "total_rows": len(df),
        "valid_rows": valid_rows,
        "invalid_rows": invalid_rows,
        "errors": errors,
        "warnings": warnings,
        "is_ready_for_import": len(errors) == 0 or valid_rows > 0
    }


@router.post("/import", response_model=ImportResponse)
def import_data(
    request: ImportRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Import validated records into the database with intelligent type coercion and schema enrichment."""
    upload_id = request.get_upload_id()
    session_data = upload_sessions.get(upload_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Upload session expired or invalid ID.")

    df: pd.DataFrame = session_data["df"]
    filename = session_data["filename"]
    raw_mappings = request.get_mappings()
    cols_list = [str(c) for c in df.columns]
    col_to_field = normalize_mapping_dict(raw_mappings, cols_list)

    # Auto-fallback for project_name if missing in mapping but block_id in raw cols
    if "project_name" not in col_to_field.values():
        for c in df.columns:
            if str(c).lower().strip() in ['block_id', 'block', 'name', 'project_name']:
                col_to_field[c] = 'project_name'
                break

    # Create dataset record
    dataset = UploadedDataset(
        filename=filename,
        total_records=len(df),
        imported_records=0,
        rejected_records=0,
        status="Pending"
    )
    db.add(dataset)
    db.flush()

    imported_count = 0
    rejected_count = 0
    errors = []

    has_floor_col = any(c.lower().strip() in ['floor_no', 'floor'] for c in df.columns)
    floor_col_name = next((c for c in df.columns if c.lower().strip() in ['floor_no', 'floor']), None)
    has_day_col = any(c.lower().strip() in ['day_number', 'day'] for c in df.columns)
    day_col_name = next((c for c in df.columns if c.lower().strip() in ['day_number', 'day']), None)

    for idx, row in df.iterrows():
        try:
            record_dict = {}
            for col, field in col_to_field.items():
                if col in row:
                    val = row[col]
                    record_dict[field] = None if pd.isna(val) else val

            raw_name = record_dict.get("project_name")
            p_name = str(raw_name).strip() if raw_name is not None and not pd.isna(raw_name) else f"Project-{idx+1}"

            # Enrich block/floor identifiers into clean project titles
            if floor_col_name and not pd.isna(row[floor_col_name]):
                floor_val = row[floor_col_name]
                day_suffix = f" (Day {row[day_col_name]})" if day_col_name and not pd.isna(row[day_col_name]) else ""
                if len(p_name) <= 3:  # e.g., 'A', 'B', '1'
                    p_name = f"Tower Block {p_name} - Floor {floor_val}{day_suffix}"

            if not p_name or p_name.lower() == "nan":
                rejected_count += 1
                errors.append(f"Row {idx+1}: Empty project name.")
                continue

            def parse_num(v, default=None, is_int=False):
                if v is None or pd.isna(v):
                    return default
                try:
                    return int(round(float(v))) if is_int else float(v)
                except Exception:
                    return default

            # Parse numeric fields
            act_prog = parse_num(record_dict.get("actual_progress"))
            plan_prog = parse_num(record_dict.get("planned_progress"))
            delay_val = parse_num(record_dict.get("delay_days"))
            wf_avail = parse_num(record_dict.get("workforce_available"), is_int=True)
            wf_total = parse_num(record_dict.get("workforce_total"), is_int=True)
            eq_avail = parse_num(record_dict.get("equipment_availability"))
            mat_avail = parse_num(record_dict.get("material_availability"))
            raw_weather = record_dict.get("weather_condition")

            # Workforce total synthesis if workforce_available is known
            if wf_total is None and wf_avail is not None:
                wf_total = max(wf_avail, int(round(wf_avail * 1.25)))

            # Equipment count scaling: if equipment is integer 1-5, convert to %
            if eq_avail is not None and eq_avail <= 10.0:
                eq_avail = min(100.0, max(25.0, eq_avail * 25.0))

            # Material availability normalization: if materials were kg/units (>100), normalize
            if mat_avail is not None and mat_avail > 100.0:
                mat_avail = min(100.0, max(50.0, (mat_avail / 12000.0) * 85.0))
            elif mat_avail is None:
                mat_avail = 85.0

            # Weather condition normalization: float factor (e.g. 1.0, 0.85) -> "Good", "Fair", "Poor"
            weather_str = "Good"
            if raw_weather is not None:
                try:
                    wf = float(raw_weather)
                    if wf >= 0.95:
                        weather_str = "Good"
                    elif wf >= 0.80:
                        weather_str = "Fair"
                    else:
                        weather_str = "Poor"
                except (ValueError, TypeError):
                    weather_str = str(raw_weather).capitalize()
                    if weather_str not in ["Good", "Fair", "Poor"]:
                        weather_str = "Good"

            # Planned progress derivation if missing
            if plan_prog is None and act_prog is not None:
                plan_prog = round(min(100.0, act_prog + (delay_val or 0.0) * 0.8), 2)

            location_val = record_dict.get("location")
            if location_val is None or str(location_val).isdigit():
                location_val = "Primary Site Hub"
            else:
                location_val = str(location_val)

            record = ImportedRecord(
                dataset_id=dataset.id,
                project_name=p_name,
                location=location_val,
                planned_progress=plan_prog,
                actual_progress=act_prog,
                workforce_total=wf_total,
                workforce_available=wf_avail,
                equipment_availability=eq_avail,
                material_availability=mat_avail,
                weather_condition=weather_str,
                delay_days=delay_val,
            )
            db.add(record)
            imported_count += 1
        except Exception as e:
            rejected_count += 1
            if len(errors) < 15:
                errors.append(f"Row {idx+1}: {str(e)}")

    dataset.imported_records = imported_count
    dataset.rejected_records = rejected_count
    dataset.status = "Completed" if imported_count > 0 else "Failed"
    db.commit()

    return ImportResponse(
        dataset_id=dataset.id,
        total_records=len(df),
        imported_records=imported_count,
        rejected_records=rejected_count,
        errors=errors[:10]
    )


@router.get("/history")
def list_datasets(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """List historical uploaded datasets."""
    datasets = db.query(UploadedDataset).order_by(UploadedDataset.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "total_records": d.total_records,
            "imported_records": d.imported_records,
            "rejected_records": d.rejected_records,
            "status": d.status,
            "created_at": d.created_at,
        }
        for d in datasets
    ]


@router.get("/sample-template")
def download_sample_template(_current_user: User = Depends(get_current_user)):
    """Download the sample CSV template for testing data ingestion."""
    base_data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")
    sample_path = os.path.join(base_data_dir, "sample_dataset.csv")
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail="Sample dataset not found.")
    return FileResponse(sample_path, media_type="text/csv", filename="sample_construction_dataset.csv")


@router.get("/large-scale-template")
def download_large_scale_template(_current_user: User = Depends(get_current_user)):
    """Download the large-scale synthetic construction dataset (3,200 records)."""
    base_data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")
    dataset_path = os.path.join(base_data_dir, "construction_large_scale_dataset.csv")
    if not os.path.exists(dataset_path):
        raise HTTPException(status_code=404, detail="Large-scale dataset not found.")
    return FileResponse(dataset_path, media_type="text/csv", filename="construction_large_scale_dataset.csv")
