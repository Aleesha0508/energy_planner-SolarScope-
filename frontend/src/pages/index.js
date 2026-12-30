import { useCallback, useEffect, useRef, useState } from "react";
import EnergyCard from "../components/EnergyCard";
import TradeTable from "../components/TradeTable";
import BuildingList from "../components/BuildingList";
import { predictSolar, getTrades, getSurplus, resetData } from "../utils/api";

export default function Home() {
    const fileInput = useRef(null);
    const [file, setFile] = useState(null);
    const [preview, setPreview] = useState(null);
    const [result, setResult] = useState(null);
    const [trades, setTrades] = useState([]);
    const [sellers, setSellers] = useState([]);
    const [buyers, setBuyers] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [meta, setMeta] = useState({
        building_id: "", building_type: "residential",
        occupants: 4, area_sq_m: 100, panel_area_sq_m: ""
    });

    const refresh = useCallback(async () => {
        try {
            const [t, s] = await Promise.all([getTrades(), getSurplus()]);
            setTrades(t); setSellers(s.sellers); setBuyers(s.buyers);
        } catch (err) {
            console.error(err);
            setError("Cannot reach the backend on port 5001. Is `python -m backend.app` running?");
        }
    }, []);

    useEffect(() => { refresh(); }, [refresh]);

    const update = (k) => (e) => setMeta({ ...meta, [k]: e.target.value });

    const pick = (e) => {
        const f = e.target.files[0];
        if (!f) return;
        setFile(f);
        setPreview(URL.createObjectURL(f));
    };

    const analyze = async () => {
        if (!file) return;
        setLoading(true); setError("");
        try {
            setResult(await predictSolar(file, meta));
            setFile(null); setPreview(null);
            if (fileInput.current) fileInput.current.value = "";
            setMeta((m) => ({ ...m, building_id: "" }));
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
                    <div className="stat"><div className="label">Buildings</div><div className="value">{sellers.length + buyers.length}</div></div>
                    <div className="stat"><div className="label">Sellers</div><div className="value pos">{sellers.length}</div></div>
                    <div className="stat"><div className="label">Buyers</div><div className="value neg">{buyers.length}</div></div>
                    <div className="stat"><div className="label">Surplus available</div><div className="value">{totalSurplus.toFixed(1)} kWh</div></div>
                </div>

                <div className="grid">
                    <div className="stack">
                        <div className="card">
                            <h3>Add a building</h3>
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
                                <label className="f">Panel area (m²)
                                    <input type="number" min="0" value={meta.panel_area_sq_m} onChange={update("panel_area_sq_m")} placeholder="default 20" />
                                </label>
                            </div>

                            <div className="drop" onClick={() => fileInput.current && fileInput.current.click()}>
                                {preview ? <img src={preview} alt="rooftop preview" /> : null}
                                {file ? file.name : "Click to choose a rooftop image"}
                            </div>
                            <input ref={fileInput} type="file" accept="image/*" onChange={pick} style={{ display: "none" }} />

                            <button className="primary" onClick={analyze} disabled={!file || loading}>
                                {loading ? "Analyzing…" : "Analyze rooftop"}
                            </button>
                            {error && <div className="error">{error}</div>}
                            <div className="note">
                                Panel area is only used if solar is detected. To add a <b>buyer</b>, upload a rooftop
                                without panels. Detection is a screening estimate, not exact.
                            </div>
                        </div>
                        {result && <EnergyCard data={result} />}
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
