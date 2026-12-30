export default function BuildingList({ title, items, kind }) {
    return (
        <div className="card">
            <h3>{title} ({items.length})</h3>
            {items.length === 0 ? (
                <div className="empty">None yet.</div>
            ) : (
                <table>
                    <thead><tr><th>Building</th><th>Generation</th><th>Use</th><th>Surplus</th></tr></thead>
                    <tbody>
                        {items.map((b) => (
                            <tr key={b.building_id}>
                                <td>{b.building_id}</td>
                                <td>{b.generation_kwh}</td>
                                <td>{b.consumption_kwh}</td>
                                <td className={kind === "seller" ? "pos" : "neg"}>
                                    {b.surplus_kwh > 0 ? "+" : ""}{b.surplus_kwh}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}
