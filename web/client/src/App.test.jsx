// Test de la page d'accueil

import { render, screen } from '@testing-library/react';
import App from './App.jsx';

describe('App', () => {
  // Le titre principal affiche le nom de la boutique
  it('affiche « Flowshopper » comme titre principal', () => {
    render(<App />);
    expect(screen.getByRole('heading', { level: 1, name: 'Flowshopper' })).toBeInTheDocument();
  });
});
