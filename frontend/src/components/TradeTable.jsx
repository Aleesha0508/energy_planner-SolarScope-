export default function TradeTable({ trades }) {
    const total = trades.reduce((a, t) => a + t.energy_kwh, 0);
    const value = trades.reduce((a, t) => a + t.value_inr, 0);
    return (
        <div className="card">
            <h3>Simulated energy sharing (per day)</h3>
            {trades.length === 0 ? (
                <div className="empty">
                    No trades yet. Add at least one building with surplus (seller) and one with a deficit (buyer).
                </div>
            ) : (
                <>
                    <table>
                        <thead>
                            <tr><th>Seller</th><th>Buyer</th><th>kWh</th><th>₹/kWh</th><th>Grid ₹/kWh</th><th>Value (₹)</th><th>Buyer saves up to (₹)</th></tr>
                        </thead>
                        <tbody>
                            {trades.map((t, i) => (
                                <tr key={`${t.from}-${t.to}-${i}`}>
                                    <td>{t.from}</td><td>{t.to}</td><td>{t.energy_kwh}</td>
                                    <td>{t.price_per_kwh}</td><td>{t.grid_rate}</td><td>{t.value_inr}</td><td>{t.saving_inr}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    <div className="note">Total planned: {total.toFixed(2)} kWh · ₹{value.toFixed(2)}. A simulation, not billing.
                        Grid rates are Tamil Nadu home rates before subsidy, so subsidised homes would save less.</div>
                </>
            )}
        </div>
    );
}
