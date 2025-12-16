from flask import Flask, render_template, request
import csv, os
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4

app = Flask(__name__)

# ------------------ DATA FUNCTIONS ------------------

def get_city_data(city):
    with open('rainfall.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row['city'].lower() == city.lower():
                return row
    return None

# ------------------ PDF GENERATOR ------------------

def generate_pdf(data):
    path = "static/rwh_report.pdf"
    pdf = SimpleDocTemplate(path, pagesize=A4)
    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph("<b>Rooftop Rainwater Harvesting Assessment Report</b>", styles['Title']))
    content.append(Paragraph(f"City: {data['city']}", styles['Normal']))
    content.append(Paragraph(f"Roof Area: {data['roof_area']} sq.m", styles['Normal']))
    content.append(Paragraph(f"Roof Type: {data['roof_type']}", styles['Normal']))
    content.append(Paragraph(f"Annual Harvestable Water: {data['harvested_water']} litres", styles['Normal']))
    content.append(Paragraph(f"Recommended Tank Size: {data['tank_size']} litres", styles['Normal']))
    content.append(Paragraph(f"Installation Cost: ₹{data['installation_cost']}", styles['Normal']))
    content.append(Paragraph(f"Annual Savings: ₹{data['annual_savings']}", styles['Normal']))
    content.append(Paragraph(f"Payback Period: {data['payback_period']} years", styles['Normal']))

    content.append(Paragraph("<b>Recommendations:</b>", styles['Heading2']))
    for r in data['recommendations']:
        content.append(Paragraph("- " + r, styles['Normal']))

    pdf.build(content)

# ------------------ ROUTES ------------------

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def calculate():
    city = request.form['city']
    roof_area = float(request.form['roof_area'])
    roof_type = request.form['roof_type']

    city_data = get_city_data(city)
    if not city_data:
        return "City not found in database"

    # Runoff coefficient
    coefficient = 0.85 if roof_type == "RCC" else 0.75 if roof_type == "Tiled" else 0.9

    months = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
    monthly_harvest = {}
    total_harvest = 0

    for m in months:
        val = float(city_data[m]) * roof_area * coefficient
        monthly_harvest[m] = round(val, 2)
        total_harvest += val

    total_harvest = round(total_harvest, 2)
    tank_size = round(total_harvest * 0.25, 2)

    # Cost-benefit
    installation_cost = round(tank_size * 6, 2)
    annual_savings = round(total_harvest * 0.005, 2)
    payback_period = round(installation_cost / annual_savings, 2) if annual_savings else 0

    # Recommendations
    recommendations = []
    if total_harvest > 100000:
        recommendations.append("Highly suitable for domestic water usage.")
    else:
        recommendations.append("Suitable for gardening and non-potable usage.")

    if roof_area < 80:
        recommendations.append("Groundwater recharge pit is recommended.")
    else:
        recommendations.append("Storage tank with recharge pit is feasible.")

    # Generate PDF
    generate_pdf({
        "city": city,
        "roof_area": roof_area,
        "roof_type": roof_type,
        "harvested_water": total_harvest,
        "tank_size": tank_size,
        "installation_cost": installation_cost,
        "annual_savings": annual_savings,
        "payback_period": payback_period,
        "recommendations": recommendations
    })

    return render_template(
        'result.html',
        city=city,
        roof_area=roof_area,
        roof_type=roof_type,
        total_harvest=total_harvest,
        tank_size=tank_size,
        monthly_harvest=monthly_harvest,
        installation_cost=installation_cost,
        annual_savings=annual_savings,
        payback_period=payback_period,
        recommendations=recommendations
    )

if __name__ == '__main__':
    app.run(debug=True)
