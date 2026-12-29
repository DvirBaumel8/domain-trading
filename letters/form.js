// Fills in the city and the state from the ZIP code. The page works the same without it.
for (const zip of document.querySelectorAll('input[name$="_zip"]')) {
  const side = zip.name.slice(0, -3), city = document.getElementById(side + 'city'), state = document.getElementById(side + 'state');
  let mine = '';                                   // what we filled in; what the customer typed is never changed
  zip.addEventListener('input', async () => {
    if (!/^\d{5}/.test(zip.value)) return;
    const asked = zip.value.slice(0, 5);
    try {
      const answer = await fetch('/zip/' + asked);
      if (!answer.ok || zip.value.slice(0, 5) !== asked) return;
      const place = await answer.json();
      if (!city.value || city.value === mine) { city.value = mine = place.city; state.value = place.state; }
    } catch { /* offline: the customer types it */ }
  });
}
