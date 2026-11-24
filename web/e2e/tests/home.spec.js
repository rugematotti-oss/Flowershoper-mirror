// Parcours minimal : la page d'accueil s'ouvre et ne présente pas d'erreur d'accessibilité

import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Accueil', () => {
  // Le nom de la boutique est visible
  test('affiche le titre Flowshopper', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1, name: 'Flowshopper' })).toBeVisible();
  });

  // Aucune violation axe (règles WCAG A et AA)
  test("respecte les règles d'accessibilité automatiques", async ({ page }) => {
    await page.goto('/');
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    expect(results.violations).toEqual([]);
  });
});
