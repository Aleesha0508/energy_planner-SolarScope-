export default function EnergyCard({ data }) {
    const s = data.surplus_kwh;
    return (
        <div className="card">
            <h3>Rooftop analysis · {data.building_id}</h3>
            <span className={`badge ${data.solar_present ? "yes" : "no"}`}>
                {data.solar_present ? "Solar likely present" : "No solar detected"}
            </span>{" "}
            <span className={`badge ${s > 0 ? "seller" : "buyer"}`}>{s > 0 ? "Seller" : "Buyer"}</span>

            <div className="note" style={{ marginTop: 14 }}>Model score: {(data.confidence * 100).toFixed(1)}%</div>
            <div className="bar"><div style={{ width: `${Math.round(data.confidence * 100)}%` }} /></div>

            <div className="kv">
                <div>Panel area<b>{data.panel_area_sq_m} m²</b></div>
                <div>Generation<b>{data.generation_kwh} kWh/day</b></div>
                <div>Consumption<b>{data.consumption_kwh} kWh/day</b></div>
                <div>Surplus<b className={s > 0 ? "pos" : "neg"}>{s > 0 ? "+" : ""}{s} kWh/day</b></div>
            </div>
        </div>
    );
}
