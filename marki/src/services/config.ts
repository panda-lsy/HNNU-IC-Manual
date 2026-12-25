export const config = Object.freeze({
  mode: 'snapshot',
  githubRepo: 'panda-lsy/HNNU-IC-Manual',
  branch: 'main',
  siteTitle: 'HNNU-Wiki',
  navbarTitle: 'HNNU-Wiki',
  upstream: 'Limnov/Marki',
});
export const loadConfig = async () => config;
export const getConfig = () => config;
