/**
 * frontend/src/components/LocationSelector.jsx
 * -----------------------------------------------
 * Pill-button location selector for the five monitored cities,
 * plus a search bar for live any-city data.
 */

import React, { useState } from 'react';
import { MapPin, Search } from 'lucide-react';

const LOCATIONS = ['Nashik', 'Mumbai', 'Pune', 'Delhi', 'Bengaluru'];

export default function LocationSelector({ selected, onSelect, onSearch, isLive }) {
  const [query, setQuery] = useState('');

  function handleSubmit(e) {
    e.preventDefault();
    const q = query.trim();
    if (q.length >= 2) {
      onSearch(q);
      setQuery('');
    }
  }

  return (
    <div className="location-selector-container">
      <div className="location-selector" role="navigation" aria-label="Location selector">
        <div className="location-selector__label">
          <MapPin size={14} />
          <span>Monitored Cities</span>
        </div>
        <div className="location-selector__pills">
          {LOCATIONS.map((loc) => {
            // It's active if it matches `selected` AND we are NOT in a live-search state
            const isActive = selected === loc && !isLive;
            return (
              <button
                key={loc}
                id={`location-btn-${loc.toLowerCase()}`}
                className={`location-pill${isActive ? ' location-pill--active' : ''}`}
                onClick={() => onSelect(loc)}
                aria-pressed={isActive}
              >
                {loc}
              </button>
            );
          })}
        </div>
      </div>

      <div className="location-search-divider" />

      <form className="location-search" onSubmit={handleSubmit} aria-label="Search for any city">
        <div className="location-search__input-wrapper">
          <Search size={14} className="location-search__icon" />
          <input
            type="text"
            className="location-search__input"
            placeholder="Search any city..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            minLength={2}
          />
        </div>
        <button type="submit" className="location-search__submit" disabled={query.trim().length < 2}>
          Live Data
        </button>
      </form>
    </div>
  );
}
