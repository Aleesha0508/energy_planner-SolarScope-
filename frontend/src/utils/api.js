import axios from "axios";

// Backend runs on 5001 because macOS AirPlay Receiver occupies port 5000.
// Override with NEXT_PUBLIC_API_BASE in frontend/.env.local if needed.
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:5001/api";

export const predictSolar = async (imageFile, meta = {}) => {
    const formData = new FormData();
    formData.append("image", imageFile);
    Object.entries(meta).forEach(([key, value]) => {
        if (value !== "" && value !== undefined && value !== null) {
            formData.append(key, value);
        }
    });
    const response = await axios.post(`${API_BASE}/predict`, formData);
    return response.data;
};

export const getTrades = async () => (await axios.get(`${API_BASE}/p2p-plan`)).data;
export const getSurplus = async () => (await axios.get(`${API_BASE}/surplus`)).data;
export const getCities = async () => (await axios.get(`${API_BASE}/cities`)).data;
export const resetData = async () => (await axios.post(`${API_BASE}/reset`)).data;
