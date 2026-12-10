"""
Synthetic Construction Project Dataset Generator for SiteSense Platform.
Generates realistic construction delay records adhering to physics-based correlations:
- Progress gap vs delay
- Workforce shortages vs delay
- Equipment downtime vs delay
- Material supply chain constraints vs delay
- Weather impacts
"""
import random
import numpy as np
import pandas as pd

def generate_dataset(num_records: int = 3200, output_path: str = "construction_large_scale_dataset.csv"):
    random.seed(42)
    np.random.seed(42)

    PROJECT_TEMPLATES = [
        ('Highland Ridge Residences Block {}', 'Residential High-Rise'),
        ('Bayview Marina Resort Wing {}', 'Hospitality & Commercial'),
        ('City Center Metro Viaduct Pier {}', 'Metro Infrastructure'),
        ('Apex Logistics Mega-Hub Zone {}', 'Industrial & Warehousing'),
        ('Tech Horizon Cyber Tower {}', 'Commercial IT Park'),
        ('Rivera Smart Township Sector {}', 'Urban Township'),
        ('East Coast Highway Package {}', 'Highway & Expressway'),
        ('Greenfield Airport Terminal Bay {}', 'Aviation Infrastructure'),
        ('North Gate Convention Hall Block {}', 'Institutional & Public'),
        ('Zuari Cable-Stayed Bridge Span {}', 'Bridge Engineering'),
        ('Solaris Renewable Energy Substation {}', 'Clean Energy Plant'),
        ('Metropolis Cancer Research Hospital Wing {}', 'Healthcare Infrastructure')
    ]

    LOCATIONS = [
        'Bengaluru', 'Mumbai', 'Hyderabad', 'Delhi NCR', 'Pune', 'Chennai',
        'Ahmedabad', 'Kolkata', 'Kochi', 'Jaipur', 'Visakhapatnam', 'Goa',
        'Nagpur', 'Indore', 'Chandigarh', 'Bhopal', 'Lucknow', 'Coimbatore'
    ]

    MANAGERS = [
        'Anil Deshmukh', 'Kavita Sen', 'George Varghese', 'Sanjay Gupta',
        'Sneha Reddy', 'Chirag Patel', 'Ravi Varma', 'Subhash Roy',
        'Manoj Joshi', 'Dominic Dias', 'Vikram Malhotra', 'Pooja Hegde',
        'Arjun Nair', 'Meera Krishnan', 'Deepak Chawla', 'Sunita Rao'
    ]

    WEATHER_CONDITIONS = ['Good', 'Fair', 'Poor']
    WEATHER_PENALTY = {'Good': 0.0, 'Fair': 1.2, 'Poor': 3.5}

    records = []

    for i in range(1, num_records + 1):
        tmpl, category = random.choice(PROJECT_TEMPLATES)
        unit_id = f'{chr(65 + (i % 26))}{((i // 26) % 15) + 1}'
        proj_name = tmpl.format(unit_id)
        
        location = random.choice(LOCATIONS)
        manager = random.choice(MANAGERS)
        
        planned_progress = round(random.uniform(10.0, 95.0), 1)
        
        if any(k in tmpl for k in ['Airport', 'Bridge', 'Metro']):
            total_workers = random.randint(250, 750)
        elif any(k in tmpl for k in ['Township', 'Residences']):
            total_workers = random.randint(120, 350)
        else:
            total_workers = random.randint(80, 250)
            
        health_draw = random.random()
        if health_draw < 0.70:
            wf_ratio = random.uniform(0.85, 0.98)
            eq_avail = round(random.uniform(80.0, 98.0), 1)
            mat_avail = round(random.uniform(80.0, 98.0), 1)
            weather = random.choices(WEATHER_CONDITIONS, weights=[0.80, 0.16, 0.04])[0]
            gap_bias = random.uniform(-2.0, 4.0)
        elif health_draw < 0.90:
            wf_ratio = random.uniform(0.70, 0.85)
            eq_avail = round(random.uniform(65.0, 80.0), 1)
            mat_avail = round(random.uniform(60.0, 80.0), 1)
            weather = random.choices(WEATHER_CONDITIONS, weights=[0.45, 0.40, 0.15])[0]
            gap_bias = random.uniform(3.0, 10.0)
        else:
            wf_ratio = random.uniform(0.50, 0.70)
            eq_avail = round(random.uniform(45.0, 65.0), 1)
            mat_avail = round(random.uniform(40.0, 60.0), 1)
            weather = random.choices(WEATHER_CONDITIONS, weights=[0.20, 0.40, 0.40])[0]
            gap_bias = random.uniform(8.0, 20.0)
            
        workers_avail = int(round(total_workers * wf_ratio))
        actual_progress = round(max(2.0, min(99.0, planned_progress - gap_bias)), 1)
        progress_gap = planned_progress - actual_progress
        
        w_loss = (1.0 - (workers_avail / total_workers)) * 100.0
        eq_loss = 100.0 - eq_avail
        mat_loss = 100.0 - mat_avail
        wthr_add = WEATHER_PENALTY[weather]
        
        raw_delay = (
            0.38 * max(0.0, progress_gap) +
            0.06 * w_loss +
            0.05 * eq_loss +
            0.07 * mat_loss +
            wthr_add +
            np.random.normal(0, 0.35)
        )
        delay_days = round(max(0.0, raw_delay), 1)
        
        records.append({
            'Project_Name': proj_name,
            'Site_Location': location,
            'Project_Manager': manager,
            'Planned_Progress_Pct': planned_progress,
            'Current_Progress_Pct': actual_progress,
            'Total_Workers': total_workers,
            'Workers_Available': workers_avail,
            'Equipment_Status_Pct': eq_avail,
            'Materials_Status_Pct': mat_avail,
            'Weather': weather,
            'Expected_Delay_Days': delay_days
        })

    df = pd.DataFrame(records)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} records saved to {output_path}")

if __name__ == "__main__":
    generate_dataset(3200, "d:/SiteSense_R/data/construction_large_scale_dataset.csv")

