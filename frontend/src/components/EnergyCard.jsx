import RoofPhoto from "./RoofPhoto";

const STATUS = {
    found: ["yes", "Panels found", "Check that the outline covers the panels. If it doesn't, enter the panel area yourself and analyze again."],
    unsure: ["maybe", "Not sure", "Our two models disagree, so no panels are counted. If you can see panels, enter their area and analyze again."],
    none: ["no", "No panels seen", "If you can see panels, enter their area and analyze again."],
};

export default function EnergyCard({ data, photo }) {
    const s = data.surplus_kwh;
    const [style, label, advice] = STATUS[data.status];
    const typed = data.area_source === "typed";
    return (
        <div className="card">
            <h3>Rooftop analysis · {data.building_id}</h3>
            {photo && <RoofPhoto src={photo} outlines={data.outlines} unsure={data.status === "unsure"} />}
            <span className={`badge ${style}`}>{label}</span>{" "}
            <span className={`badge ${s > 0 ? "seller" : s < 0 ? "buyer" : "no"}`}>
                {s > 0 ? "Seller" : s < 0 ? "Buyer" : "Balanced"}
            </span>
            <div className="note">{typed ? "Using the panel area you entered, not the outline." : advice}
                {!typed && data.status === "unsure" && data.outlined_area_sq_m > 0 &&
                    ` The dashed outline covers about ${data.outlined_area_sq_m} m².`}
            </div>

            <div className="kv">
                <div>Panel area ({typed ? "entered" : "from photo"})<b>{data.panel_area_sq_m} m²</b></div>
                <div>Generation<b>{data.generation_kwh} kWh/day</b>
                    {data.generation_kwh > 0 && <span>likely {data.generation_range_kwh.join(" to ")}</span>}</div>
                <div>Use ({data.consumption_source === "bill" ? "from bill" : "rough guess"})<b>{data.consumption_kwh} kWh/day</b></div>
                <div>Surplus<b className={s > 0 ? "pos" : "neg"}>{s > 0 ? "+" : ""}{s} kWh/day</b></div>
            </div>
        </div>
    );
}
