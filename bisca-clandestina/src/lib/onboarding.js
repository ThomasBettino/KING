// Registrazione al primo avvio: cosa chiedere e da dove partire.

/**
 * Cosa chiedere quando si apre l'app:
 * - 'register': questo telefono non sa chi sei → nome + foto
 * - 'photo': sei registrato ma senza foto → te la chiediamo (una volta sola)
 * - null: niente
 */
export function onboardingNeeded({ mePlayer, askedPhoto }) {
  if (!mePlayer) return 'register';
  if (!mePlayer.photo && !askedPhoto) return 'photo';
  return null;
}

/**
 * Primo passo della registrazione.
 * - 'join': app vuota e non collegata (es. appena messa sulla Home dell'iPhone) → prima il link d'invito
 * - 'loading': collegata ma il gruppo non è ancora arrivato → aspetta, così non nascono doppioni
 * - 'who': scegli il tuo nome tra quelli del gruppo
 * - 'name': nessuno nel gruppo → ti registri tu
 */
export function firstStep({ mode, syncEnabled, players, synced }) {
  if (mode === 'photo') return 'photo';
  if (!syncEnabled && players.length === 0) return 'join';
  if (syncEnabled && players.length === 0 && !synced) return 'loading';
  return players.length ? 'who' : 'name';
}
