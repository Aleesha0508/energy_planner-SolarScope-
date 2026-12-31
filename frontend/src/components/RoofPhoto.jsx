import { useState } from "react";

/**
 * The roof photo with the detected panel outlines on top.
 * With onMeasure, two clicks draw a line; it reports the line's length as a share of the photo's width.
 */
export default function RoofPhoto({ src, outlines = [], unsure = false, onMeasure }) {
    const [size, setSize] = useState(null);
    const [points, setPoints] = useState([]);

    const click = (e) => {
        if (!onMeasure || !size) return;
        const box = e.currentTarget.getBoundingClientRect();
        const p = [((e.clientX - box.left) / box.width) * size.w, ((e.clientY - box.top) / box.height) * size.h];
        const next = points.length === 1 ? [points[0], p] : [p];
        setPoints(next);
        onMeasure(next.length === 2
            ? Math.hypot(next[1][0] - next[0][0], next[1][1] - next[0][1]) / size.w
            : null);
    };

    const dot = size ? size.w / 90 : 0;
    return (
        <div className={`roof ${onMeasure ? "measuring" : ""}`} onClick={click}>
            <img src={src} alt="Roof from above"
                onLoad={(e) => setSize({ w: e.target.naturalWidth, h: e.target.naturalHeight })} />
            {size && (
                <svg viewBox={`0 0 ${size.w} ${size.h}`}>
                    {outlines.map((o, i) => (
                        <polygon key={i} className={unsure ? "unsure" : ""} points={o.map(([x, y]) => `${x * size.w},${y * size.h}`).join(" ")} />
                    ))}
                    {points.length === 2 && (
                        <line x1={points[0][0]} y1={points[0][1]} x2={points[1][0]} y2={points[1][1]} />
                    )}
                    {points.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={dot} />)}
                </svg>
            )}
        </div>
    );
}
