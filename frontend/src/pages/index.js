import { useCallback, useEffect, useRef, useState } from "react";
import EnergyCard from "../components/EnergyCard";
import RoofPhoto from "../components/RoofPhoto";
import TradeTable from "../components/TradeTable";
import BuildingList from "../components/BuildingList";
import { predictSolar, getTrades, getSurplus, getCities, resetData } from "../utils/api";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
    "October", "November", "December", "Whole-year average"];

export default function Home() {
    const fileInput = useRef(null);
    const [file, setFile] = useState(null);
    const [preview, setPreview] = useState(null);
    const [result, setResult] = useState(null);
    const [trades, setTrades] = useState([]);
    const [sellers, setSellers] = useState([]);
    const [buyers, setBuyers] = useState([]);
    const [balanced, setBalanced] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [meta, setMeta] = useState({
        building_id: "", building_type: "residential",
        occupants: 4, area_sq_m: 100, panel_area_sq_m: "", photo_width_m: "",
        city: "Chennai", month: 13, bill_units: "", bill_months: 2
    });
    const [cities, setCities] = useState(["Chennai"]);
    const [analyzedPhoto, setAnalyzedPhoto] = useState(null);
    const [lineShare, setLineShare] = useState(null);   // drawn line / photo width
    const [lineLength, setLineLength] = useState("");

    const refresh = useCallback(async () => {
        try {
            const [t, s] = await Promise.all([getTrades(), getSurplus()]);
            setTrades(t); setSellers(s.sellers); setBuyers(s.buyers); setBalanced(s.balanced);
        } catch (err) {
            console.error(err);
            setError("Cannot reach the backend on port 5001. Is `python -m backend.app` running?");
        }
    }, []);

    useEffect(() => { refresh(); getCities().then(setCities).catch(() => {}); }, [refresh]);

    const update = (k) => (e) => setMeta({ ...meta, [k]: e.target.value });

    const pick = (e) => {
        const f = e.target.files[0];
        if (!f) return;
        setFile(f);
        setPreview(URL.createObjectURL(f));
        setResult(null); setError(""); setLineShare(null); setLineLength("");
        // Clear the last building's ID, so this photo does not overwrite it. Keep one typed since.
        setMeta((m) => ({ ...m, building_id: m.building_id === result?.building_id ? "" : m.building_id, photo_width_m: "",
            panel_area_sq_m: "", bill_units: "" }));
    };

    const measure = (share, length) => {
        setLineShare(share); setLineLength(length);
        if (share > 0 && Number(length) > 0) {
            setMeta((m) => ({ ...m, photo_width_m: (Number(length) / share).toFixed(1) }));
        }
    };

    const analyze = async () => {
        if (!file) return;
        setLoading(true); setError("");
        try {
            const answer = await predictSolar(file, meta);
            setResult(answer);
            setMeta((m) => ({ ...m, building_id: answer.building_id }));
            // The photo stays selected, so a wrong area can be corrected and analyzed again.
            setAnalyzedPhoto(preview);
            await refresh();
        } catch (err) {
            console.error(err);
            setError(err.response?.data?.error ||
                (err.response ? `Server error (${err.response.status}). Check the Flask terminal.`
                              : "Cannot reach the backend on port 5001."));
        }
        setLoading(false);
    };

    const reset = async () => {
        if (!window.confirm("Delete all buildings and start fresh?")) return;
        try {
            await resetData();
            setResult(null);
            setError("");
            await refresh();
        } catch (err) {
            setError("Could not reset data. Restart the backend and try again.");
        }
    };

    const totalSurplus = sellers.reduce((a, b) => a + b.surplus_kwh, 0);

    return (
        <>
            <div className="header">
                <div className="header-inner">
                    <h1>⚡ SolarScope</h1>
                    <p>Detect rooftop solar, estimate surplus, plan peer-to-peer energy sharing.</p>
                    <button className="ghost" onClick={reset}>Reset data</button>
                </div>
            </div>

            <div className="container">
                <div className="stats">
                    <div className="stat"><div className="label">Buildings</div><div className="value">{sellers.length + buyers.length + balanced.length}</div></div>
                    <div className="stat"><div className="label">Sellers</div><div className="value pos">{sellers.length}</div></div>
                    <div className="stat"><div className="label">Buyers</div><div className="value neg">{buyers.length}</div></div>
                    <div className="stat"><div className="label">Surplus available</div><div className="value">{totalSurplus.toFixed(1)} kWh</div></div>
                </div>

                <div className="grid">
                    <div className="stack">
                        <div className="card">
                            <h3>Add a building</h3>
                            <fieldset disabled={loading}>
                            <label className="f">Building ID
                                <input value={meta.building_id} onChange={update("building_id")} placeholder="e.g. House A" />
                            </label>
                            <div className="row2">
                                <label className="f">Type
                                    <select value={meta.building_type} onChange={update("building_type")}>
                                        <option value="residential">Residential</option>
                                        <option value="commercial">Commercial</option>
                                        <option value="institutional">Institutional</option>
                                    </select>
                                </label>
                                <label className="f">Occupants
                                    <input type="number" min="1" value={meta.occupants} onChange={update("occupants")} />
                                </label>
                                <label className="f">Built-up area (m²)
                                    <input type="number" min="1" value={meta.area_sq_m} onChange={update("area_sq_m")} />
                                </label>
                                <label className="f">Panel area, if you know it (m²)
                                    <input type="number" min="0" value={meta.panel_area_sq_m} onChange={update("panel_area_sq_m")} placeholder="measured from photo" />
                                </label>
                            </div>

                            <div className="row2">
                                <label className="f">Nearest city
                                    <select value={meta.city} onChange={update("city")}>
                                        {cities.map((c) => <option key={c}>{c}</option>)}
                                    </select>
                                </label>
                                <label className="f">Sunlight for
                                    <select value={meta.month} onChange={update("month")}>
                                        {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
                                    </select>
                                </label>
                                <label className="f">Units on electricity bill
                                    <input type="number" min="0" value={meta.bill_units} onChange={update("bill_units")} placeholder="rough guess if empty" />
                                </label>
                                <label className="f">Bill covers
                                    <select value={meta.bill_months} onChange={update("bill_months")}>
                                        <option value={2}>2 months</option>
                                        <option value={1}>1 month</option>
                                    </select>
                                </label>
                            </div>

                            <div className="drop" onClick={() => !loading && fileInput.current?.click()}>
                                {file ? file.name : "Click to choose a rooftop image"}
                            </div>
                            <input ref={fileInput} type="file" accept="image/*" onChange={pick} style={{ display: "none" }} />

                            {preview && (
                                <>
                                    <RoofPhoto key={preview} src={preview} onMeasure={(share) => !loading && measure(share, lineLength)} />
                                    <div className="row2">
                                        <label className="f">Photo width on the ground (m)
                                            <input type="number" min="8" max="100" value={meta.photo_width_m} onChange={update("photo_width_m")} placeholder="e.g. 28" />
                                        </label>
                                        <label className="f">Or: length of your line (m)
                                            <input type="number" min="0" value={lineLength} disabled={!lineShare}
                                                onChange={(e) => measure(lineShare, e.target.value)} placeholder="click 2 points" />
                                        </label>
                                    </div>
                                    <div className="note">
                                        Don't know the width? Click both ends of something you know the length of, such as a
                                        car (about 4 m) or a wall, then enter its length.
                                    </div>
                                </>
                            )}

                            <button className="primary" onClick={analyze} disabled={!file || !(Number(meta.photo_width_m) > 0) || loading}>
                                {loading ? "Analyzing…" : "Analyze rooftop"}
                            </button>
                            {error && <div className="error">{error}</div>}
                            <div className="note">
                                Use a sharp photo taken from straight above. To add a <b>buyer</b>, upload a roof without
                                panels. Results are estimates, not measurements.
                            </div>
                            </fieldset>
                        </div>
                        {result && <EnergyCard data={result} photo={analyzedPhoto} />}
                    </div>

                    <div className="stack">
                        <TradeTable trades={trades} />
                        <div className="two" style={{ marginTop: 20 }}>
                            <BuildingList title="Sellers" items={sellers} kind="seller" />
                            <BuildingList title="Buyers" items={buyers} kind="buyer" />
                        </div>
                    </div>
                </div>
            </div>
        </>
    );
}
