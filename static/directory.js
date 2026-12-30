/* The same pure search functions power autocomplete and the college list. */
const Directory = (() => {
  function words(text) {
    return text.toLowerCase().replace(/\./g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }

  function matches(text, phrase) {
    const wanted = words(phrase);
    if (!wanted) return !phrase.trim();
    const haystack = words(text).split(' ');
    return wanted.split(' ').every(word => haystack.some(part => part.startsWith(word)));
  }

  function search(institutions, all, {phrase = '', stream = '', city = '', mode = ''}) {
    const grouped = new Map();
    for (const p of all) {
      if (!grouped.has(p.school)) grouped.set(p.school, []);
      grouped.get(p.school).push(p);
    }
    const rows = [];
    for (const school of institutions) {
      if (city && school.city !== city) continue;
      const programmes = (grouped.get(school) || []).filter(p => {
        if ((mode && p.mode !== mode) || (stream && p.stream !== stream)) return false;
        const fields = [school.name, school.city, school.keywords, p.title, p.stream, p.keywords, p.mode];
        if (p.mode === 'Regular') fields.push('on campus');
        return matches(fields.join(' '), phrase);
      });
      if (programmes.length) rows.push({school, programmes});
    }
    return rows;
  }

  return {matches, search};
})();
