import pandas as pd
import numpy as np
import os

if os.path.exists('/mnt/data/Carbon Emission.csv'):
    df = pd.read_csv('/mnt/data/Carbon Emission.csv')
    os.makedirs('data', exist_ok=True)
    df.to_csv('data/cleaned_carbon.csv', index=False)
    print('Copied uploaded dataset to data/cleaned_carbon.csv')
else:
    # fallback synthetic generator
    np.random.seed(42)
    N = 2000
    diets = ['veg','non-veg','pescatarian','omnivore','vegetarian']
    body = ['underweight','normal','overweight','obese']
    transports = ['public','private','walk_bicycle']
    heat = ['coal','natural gas','electricity','wood']
    rows = []
    for i in range(N):
        km = np.random.randint(0,800)
        elec = np.random.randint(50,800)
        diet = np.random.choice(diets)
        lpg = np.random.randint(0,4)
        waste = np.random.randint(0,20)
        transport = np.random.choice(transports)
        vehicle = 'petrol' if transport=='private' else 'none'
        grocery = np.random.randint(50,500)
        air = np.random.choice(['never','rarely','sometimes','frequently'], p=[0.5,0.2,0.2,0.1])
        shower = np.random.choice(['less frequently','daily','more frequently','twice a day'])
        heat_src = np.random.choice(heat)
        energy_eff = np.random.choice(['yes','no','sometimes'])
        waste_size = np.random.choice(['small','medium','large'])
        waste_count = np.random.randint(0,10)
        recycling = "['Paper']" if np.random.rand()<0.6 else "['Paper','Plastic']"
        cooking = "['Stove']"
        # simple synthetic target
        transport_em = km * 0.21
        electricity_em = elec * 0.45
        diet_em = 5 if diet in ['veg','vegetarian'] else 20
        lpg_em = lpg * 6.0
        waste_em = waste * 0.2
        total = transport_em + electricity_em + diet_em + lpg_em + waste_em + grocery*0.2
        rows.append({
            'Body Type': np.random.choice(body),
            'Sex': np.random.choice(['male','female']),
            'Diet': diet,
            'How Often Shower': shower,
            'Heating Energy Source': heat_src,
            'Transport': transport,
            'Vehicle Type': vehicle,
            'Social Activity': np.random.choice(['often','sometimes','never']),
            'Monthly Grocery Bill': grocery,
            'Frequency of Traveling by Air': air,
            'Vehicle Monthly Distance Km': km,
            'Waste Bag Size': waste_size,
            'Waste Bag Weekly Count': waste_count,
            'Energy efficiency': energy_eff,
            'Recycling': recycling,
            'Cooking_With': cooking,
            'CarbonEmission': total
        })
    df = pd.DataFrame(rows)
    os.makedirs('data', exist_ok=True)
    df.to_csv('data/cleaned_carbon.csv', index=False)
    print('Generated synthetic dataset at data/cleaned_carbon.csv')
