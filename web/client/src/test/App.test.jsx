import { describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from '../App.jsx';
import { save } from '../lib/storage.js';
import { mockFetch } from './fixtures.js';

function renderApp(path = '/', { loggedIn = true } = {}) {
  if (loggedIn) save('fs.villager', { id: '1', name: 'Marie', species: 'Chien' });
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

describe('Boutique', () => {
  it('redirige vers la connexion puis connecte un villageois', async () => {
    mockFetch();
    const user = userEvent.setup();
    renderApp('/', { loggedIn: false });

    await user.type(screen.getByLabelText('Rechercher un villageois'), 'tom');
    expect(screen.queryByText('Marie')).not.toBeInTheDocument();
    await user.click(await screen.findByRole('button', { name: /Tom Nook/ }));

    expect(await screen.findByText('Bonjour, Tom Nook')).toBeInTheDocument();
  });

  it('affiche une erreur si les villageois ne chargent pas', async () => {
    mockFetch({ 'GET /api/villagers': new Error('down') });
    renderApp('/', { loggedIn: false });
    expect(await screen.findByRole('alert')).toHaveTextContent('Impossible de charger');
  });

  it('affiche les suggestions et le catalogue, ajoute au panier et annule', async () => {
    mockFetch();
    const user = userEvent.setup();
    renderApp();

    const reco = await screen.findByRole('region', { name: "N'oubliez pas…" });
    expect(within(reco).getByText('Vous en achetez chaque semaine')).toBeInTheDocument();
    expect(await screen.findByText('3 produits')).toBeInTheDocument();

    const catalog = screen.getByRole('region', { name: 'Tous les produits' });
    await user.click(within(catalog).getByRole('button', { name: /Ajouter Pommes au panier/ }));
    expect(screen.getAllByRole('link', { name: 'Panier, 1 article' })).toHaveLength(2);

    await user.click(within(catalog).getByRole('button', { name: 'Ajouter un Pommes' }));
    expect(screen.getAllByRole('link', { name: 'Panier, 2 articles' })).toHaveLength(2);

    await user.click(screen.getByRole('button', { name: 'Annuler' }));
    expect(screen.getAllByRole('link', { name: 'Panier, 0 article' })).toHaveLength(2);
  });

  it('cache les suggestions pendant une recherche', async () => {
    mockFetch();
    renderApp('/?q=pain');
    expect(await screen.findByText('3 produits')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: "N'oubliez pas…" })).not.toBeInTheDocument();
  });

  it('fonctionne sans suggestions quand l’IA est indisponible', async () => {
    mockFetch({ 'GET /api/recommendations': new Error('timeout') });
    renderApp();
    expect(await screen.findByText('3 produits')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: "N'oubliez pas…" })).not.toBeInTheDocument();
  });

  it('signale le catalogue indisponible', async () => {
    mockFetch({ 'GET /api/products': new Error('down') });
    renderApp();
    expect(await screen.findByText('Le catalogue est indisponible pour le moment.')).toBeInTheDocument();
  });
});

describe('Préférences et allergènes', () => {
  it('signale et masque les produits avec un allergène évité', async () => {
    mockFetch();
    const user = userEvent.setup();
    renderApp('/preferences');

    await user.click(screen.getByLabelText('gluten'));
    await user.selectOptions(screen.getByLabelText('Taille du texte'), 'large');
    await user.click(screen.getByLabelText('Contraste renforcé'));
    expect(document.documentElement.dataset.textSize).toBe('large');
    expect(document.documentElement.dataset.contrast).toBe('high');

    await user.click(screen.getAllByRole('link', { name: 'Boutique' })[0]);
    expect(await screen.findByText('Contient : gluten')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: "N'oubliez pas…" })).toBeInTheDocument();
    expect(screen.queryByText('Vous en achetez chaque semaine')).not.toBeInTheDocument();

    await user.click(screen.getByLabelText('Masquer les produits avec mes allergènes'));
    expect(await screen.findByText('2 produits')).toBeInTheDocument();

    await user.click(screen.getAllByRole('link', { name: 'Mes préférences' })[0]);
    await user.click(screen.getByRole('button', { name: 'Réinitialiser mes préférences' }));
    expect(screen.getByLabelText('gluten')).not.toBeChecked();
  });
});

describe('Produit et panier', () => {
  it('affiche une fiche produit et ajoute au panier', async () => {
    mockFetch();
    const user = userEvent.setup();
    renderApp('/produit/11');

    expect(await screen.findByRole('heading', { name: 'Pain de mie' })).toBeInTheDocument();
    expect(screen.getByText(/gluten, lait/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Ajouter au panier' }));
    expect(screen.getByRole('group', { name: 'Quantité de Pain de mie' })).toBeInTheDocument();
  });

  it('gère un produit introuvable et une page inconnue', async () => {
    mockFetch();
    const { unmount } = renderApp('/produit/999');
    expect(await screen.findByRole('heading', { name: 'Produit introuvable' })).toBeInTheDocument();
    unmount();
    renderApp('/nimporte-quoi');
    expect(screen.getByRole('heading', { name: 'Page introuvable' })).toBeInTheDocument();
  });

  it('modifie et vide le panier', async () => {
    mockFetch();
    save('fs.cart.1', { lines: [{ product: { id: '10', name: 'Pommes', category: 'Fruits', price: 2.5, unit: 'kg', image: null, allergens: [] }, qty: 2 }] });
    const user = userEvent.setup();
    renderApp('/panier');

    expect(screen.getByText(/Total : 5,00/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Retirer un Pommes' }));
    expect(screen.getByText(/Total : 2,50/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Retirer Pommes' }));
    expect(screen.getByRole('heading', { name: 'Votre panier est vide' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Annuler' }));
    expect(screen.getByText(/Total : 2,50/)).toBeInTheDocument();
  });

  it('déconnecte le villageois', async () => {
    mockFetch();
    const user = userEvent.setup();
    renderApp('/panier');
    await user.click(screen.getByRole('button', { name: 'Changer de villageois' }));
    expect(await screen.findByLabelText('Rechercher un villageois')).toBeInTheDocument();
  });
});

describe('Consentement', () => {
  it('demande le consentement, puis envoie les événements au format du contrat', async () => {
    const { flush } = await import('../lib/events.js');
    const fetch = mockFetch();
    const user = userEvent.setup();
    renderApp();

    const banner = await screen.findByRole('region', { name: 'Vos données, vos choix' });
    await user.click(within(banner).getByRole('button', { name: 'Tout accepter' }));
    expect(screen.queryByRole('region', { name: 'Vos données, vos choix' })).not.toBeInTheDocument();

    const reco = await screen.findByRole('region', { name: "N'oubliez pas…" });
    await user.click(within(reco).getByRole('button', { name: /Ajouter Pain de mie au panier/ }));
    await flush();

    const events = fetch.mock.calls
      .filter(([url]) => url === '/api/events')
      .flatMap(([, opts]) => JSON.parse(opts.body).events);
    const names = events.map((e) => e.name);
    expect(names).toEqual(expect.arrayContaining(['suggestion_shown', 'cart_item_added', 'suggestion_added_to_cart']));
    expect(events.every((e) => e.villager_id === '1' && e.simulated === false)).toBe(true);
    expect(events.find((e) => e.name === 'cart_item_added').payload).toEqual({ product_id: '11', quantity: 1, source: 'suggestion' });
  });

  it('n’envoie rien après un refus et permet de changer d’avis dans les préférences', async () => {
    const { flush } = await import('../lib/events.js');
    const fetch = mockFetch();
    const user = userEvent.setup();
    renderApp('/preferences');

    await user.click(await screen.findByRole('button', { name: 'Tout refuser' }));
    const perso = screen.getByRole('checkbox', { name: /Personnaliser mes suggestions/ });
    expect(perso).not.toBeChecked();
    await flush();
    expect(fetch.mock.calls.some(([url]) => url === '/api/events')).toBe(false);

    await user.click(perso);
    expect(perso).toBeChecked();
    expect(JSON.parse(localStorage.getItem('fs.consent'))['1']).toMatchObject({ personalization: true, analytics: false });
  });
});
