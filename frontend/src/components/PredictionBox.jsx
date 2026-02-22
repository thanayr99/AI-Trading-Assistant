export default function PredictionBox({ prediction }) {
  if (!prediction) return null;

  return (
    <div className="glass">
      <h3 className="mb-2 text-lg font-semibold text-slate-100">AI Prediction</h3>
      <div className="grid grid-cols-2 gap-2 text-sm">
        <p>Direction: <strong>{prediction.prediction}</strong></p>
        <p>Probability: <strong>{(prediction.probability * 100).toFixed(1)}%</strong></p>
        <p>Confidence: <strong>{prediction.confidence}</strong></p>
        <p>Risk: <strong>{prediction.risk_level}</strong></p>
      </div>
    </div>
  );
}
