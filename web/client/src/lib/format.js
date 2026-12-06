const euros = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });

export const formatPrice = (value) => euros.format(Number(value) || 0);

export const pluralize = (n, one, many) => `${n} ${n > 1 ? many : one}`;
