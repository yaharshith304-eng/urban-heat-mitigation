
import { useState } from 'react';
import { Satellite, ChevronDown, ChevronUp } from 'lucide-react';
import './ValidationBadge.css';

export default function ValidationBadge({ validation }) {
  const [expanded, setExpanded] = useState(false);

  if (!validation || !validation.available) return null;

  const {
    validation: stats,
    scene_datetime,
    cloud_cover_pct,
    platform,
    cells_covered,
    total_cells,
    validation_note,
  } = validation;

  const coveragePct =
    total_cells > 0
      ? ((cells_covered / total_cells) * 100).toFixed(1)
      : null;

  const sceneDate = scene_datetime
    ? new Date(scene_datetime).toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
    : 'Not available';

  const hasStats = stats && (
    stats.rmse_c != null ||
    stats.mae_c != null ||
    stats.correlation != null
  );

  return (
    <div className={`validation-badge${expanded ? ' expanded' : ''} weak-match`}>
      <button
        className="validation-badge-trigger"
        onClick={() => setExpanded((e) => !e)}
        aria-expanded={expanded}
      >
        <Satellite size={13} />
        <span>Landsat diagnostic comparison</span>
        {stats?.rmse_c != null && (
          <span className="validation-rmse">
            RMSE: {stats.rmse_c}°C
          </span>
        )}
        {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
      </button>

      {expanded && (
        <div className="validation-detail">
          <div className="validation-row">
            <span>Satellite</span>
            <strong>
              {platform === 'landsat-9'
                ? 'Landsat 9'
                : platform === 'landsat-8'
                  ? 'Landsat 8'
                  : platform || 'Not available'}
            </strong>
          </div>

          <div className="validation-row">
            <span>Scene date</span>
            <strong>{sceneDate}</strong>
          </div>

          <div className="validation-row">
            <span>Cloud cover</span>
            <strong>
              {cloud_cover_pct != null
                ? `${cloud_cover_pct}%`
                : 'Not available'}
            </strong>
          </div>

          <div className="validation-row">
            <span>Grid coverage</span>
            <strong>
              {coveragePct != null
                ? `${coveragePct}% (${cells_covered}/${total_cells})`
                : 'Not available'}
            </strong>
          </div>

          {hasStats && (
            <>
              <div className="validation-divider" />

              {stats.rmse_c != null && (
                <div className="validation-row">
                  <span>RMSE</span>
                  <strong>{stats.rmse_c}°C</strong>
                </div>
              )}

              {stats.mae_c != null && (
                <div className="validation-row">
                  <span>MAE</span>
                  <strong>{stats.mae_c}°C</strong>
                </div>
              )}

              {stats.correlation != null && (
                <div className="validation-row">
                  <span>Spatial correlation</span>
                  <strong>{stats.correlation}</strong>
                </div>
              )}
            </>
          )}

          <p className="validation-note">
            Diagnostic comparison of the synthetic land-surface
            temperature estimates with Landsat observations from
            a single satellite scene. This is not independent
            validation of the trained XGBoost model. Results show
            differences between the two datasets and should not
            be interpreted as proof of real-world prediction accuracy.
          </p>

          {validation_note && (
            <p className="validation-note">
              {validation_note}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
