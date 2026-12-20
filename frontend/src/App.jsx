import { useState, useEffect } from 'react';
import { Routes, Route, NavLink } from 'react-router-dom';
import {
  Map,
  BarChart3,
  Layers,
  ChevronDown,
  Sun,
  Moon,
  Info,
  PanelLeftClose,
  PanelLeftOpen,
  Leaf,
  Activity
} from 'lucide-react';

import './App.css';
import { API_BASE } from './api';
import { useTheme } from './ThemeContext';
import AboutModal from './components/AboutModal';
import ServerWakingNotice from './components/ServerWakingNotice';

import MapView from './pages/MapView';
import DriversView from './pages/DriversView';
import ScenarioView from './pages/ScenarioView';

function App() {
  const { theme, toggleTheme } = useTheme();

  const [showAbout, setShowAbout] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem('urban-heat-sidebar-collapsed') === 'true'
  );

  const [cities, setCities] = useState([]);
  const [selectedCity, setSelectedCity] = useState(null);
  const [loadingCities, setLoadingCities] = useState(true);
  const [citiesError, setCitiesError] = useState(null);

  const toggleSidebar = () => {
    setSidebarCollapsed((current) => {
      const next = !current;
      localStorage.setItem('urban-heat-sidebar-collapsed', String(next));
      return next;
    });
  };

  const fetchCities = () => {
    setLoadingCities(true);
    setCitiesError(null);

    fetch(`${API_BASE}/api/v1/cities`)
      .then((res) => {
        if (!res.ok) throw new Error(`Server returned ${res.status}`);
        return res.json();
      })
      .then((data) => {
        const availableCities = data.cities || [];
        setCities(availableCities);
        setSelectedCity((current) =>
          availableCities.some((city) => city.id === current)
            ? current
            : data.default_city || availableCities[0]?.id || null
        );
      })
      .catch((err) => {
        console.error('Failed to load city list:', err);
        setCitiesError(err.message || 'Could not reach the server.');
      })
      .finally(() => setLoadingCities(false));
  };

  useEffect(() => {
    fetchCities();
  }, []);

  const activeCity = cities.find((city) => city.id === selectedCity);

  return (
    <div className={`app-container ${theme}-theme`}>

      {/* SIDEBAR */}
      <aside className={`sidebar glass-panel${sidebarCollapsed ? ' collapsed' : ''}`}>

        <div className="sidebar-header">

          <div className="logo-icon">
            <Leaf size={23} />
          </div>

          <div className="logo-text">
            <h2>GreenShield <span>AI</span></h2>
            <p>Urban Heat Intelligence</p>
          </div>

          <button
            className="sidebar-collapse-btn"
            onClick={toggleSidebar}
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {sidebarCollapsed
              ? <PanelLeftOpen size={17} />
              : <PanelLeftClose size={17} />}
          </button>

        </div>

        {/* CITY SELECTOR */}
        <div className="city-selector-wrap">

          <label htmlFor="city-select" className="city-selector-label">
            MONITORING LOCATION
          </label>

          <div className="city-selector">

            <select
              id="city-select"
              value={selectedCity || ''}
              onChange={(e) => setSelectedCity(e.target.value)}
              disabled={loadingCities || cities.length === 0}
            >
              {loadingCities && <option value="">Loading cities...</option>}

              {!loadingCities && cities.length === 0 && (
                <option value="">No cities available</option>
              )}

              {cities.map((city) => (
                <option key={city.id} value={city.id}>
                  {city.name}
                  {city.country === 'India' ? '' : `, ${city.country}`}
                </option>
              ))}
            </select>

            <ChevronDown size={16} className="city-selector-chevron" />

          </div>
        </div>

        {/* NAVIGATION */}
        <div className="nav-section-label">WORKSPACE</div>

        <nav className="sidebar-nav">

          <NavLink
            to="/"
            className={({ isActive }) =>
              isActive ? 'nav-item active' : 'nav-item'
            }
            end
          >
            <Map size={19} />
            <span>Heat Intelligence</span>
          </NavLink>

          <NavLink
            to="/drivers"
            className={({ isActive }) =>
              isActive ? 'nav-item active' : 'nav-item'
            }
          >
            <BarChart3 size={19} />
            <span>AI Heat Drivers</span>
          </NavLink>

          <NavLink
            to="/scenarios"
            className={({ isActive }) =>
              isActive ? 'nav-item active' : 'nav-item'
            }
          >
            <Layers size={19} />
            <span>Mitigation Lab</span>
          </NavLink>

        </nav>

        {/* SIDEBAR FOOTER */}
        <div className="sidebar-footer">

          <div className="system-status">
            <Activity size={14} />
            <span>Climate Intelligence Platform</span>
          </div>

          <button
            className="instructions-row"
            onClick={() => setShowAbout(true)}
          >
            <span className="instructions-label">About GreenShield AI</span>
            <Info size={15} />
          </button>

          <div className="theme-toggle-row">

            <span className="theme-toggle-label">
              {theme === 'light' ? <Sun size={14} /> : <Moon size={14} />}
              {theme === 'light' ? 'Light mode' : 'Dark mode'}
            </span>

            <button
              className={`theme-toggle-btn${theme === 'light' ? ' is-light' : ''}`}
              onClick={toggleTheme}
              aria-label="Toggle light and dark theme"
            >
              <span className="toggle-thumb">
                {theme === 'light'
                  ? <Sun size={11} />
                  : <Moon size={11} />}
              </span>
            </button>

          </div>
        </div>

      </aside>

      {/* RESTORE SIDEBAR */}
      {sidebarCollapsed && (
        <button
          className="sidebar-restore-btn"
          onClick={toggleSidebar}
          aria-label="Expand sidebar"
        >
          <PanelLeftOpen size={18} />
        </button>
      )}

      {/* MAIN CONTENT */}
      <main className="main-content">

        {selectedCity && (
          <Routes>
            <Route
              path="/"
              element={
                <MapView
                  key={selectedCity}
                  city={selectedCity}
                  cityInfo={activeCity}
                />
              }
            />

            <Route
              path="/drivers"
              element={
                <DriversView
                  key={selectedCity}
                  city={selectedCity}
                  cityInfo={activeCity}
                />
              }
            />

            <Route
              path="/scenarios"
              element={
                <ScenarioView
                  key={selectedCity}
                  city={selectedCity}
                  cityInfo={activeCity}
                />
              }
            />
          </Routes>
        )}

        {!selectedCity && (
          <ServerWakingNotice
            onRetry={fetchCities}
            error={citiesError}
          />
        )}

      </main>

      {showAbout && (
        <AboutModal onClose={() => setShowAbout(false)} />
      )}

    </div>
  );
}

export default App;