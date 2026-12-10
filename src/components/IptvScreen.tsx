import React, {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from 'react';
import type {
  IptvCategory,
  IptvChannel,
  LanguageCode,
  UserPlaylistSource,
} from '../types';
import type { KpTheme } from '../themes';
import { tr } from '../i18n';
import { HeaderBar } from './HeaderBar';
import {
  FooterBar,
  ModernBackdrop,
  modernCardStyle,
  modernPanelStyle,
  modernPillStyle,
  rgbToRgba,
  themeHairline,
} from './R36SIcons';
import type { R36SButton } from './R36SControls';

export interface IptvScreenHandle {
  handleButton: (btn: R36SButton) => void;
  focusSearch: () => void;
  refreshCurrent: () => void;
  openAddUrl: () => void;
}

interface IptvScreenProps {
  theme: KpTheme;
  themeIndex: number;
  language: LanguageCode;
  locationLabel: string;
  toast: string | null;
  notify: (msg: string) => void;
  onBackHome: () => void;
  onPlayItem: (item: IptvChannel, sourceLabel: string) => void;
}

const VIRTUAL_KB_ROWS: string[][] = [
  ['https://', 'http://', '.m3u8', '.m3u', '.txt', '/', ':', '.', '-', '_'],
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
  ['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'],
  ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', '?'],
  ['z', 'x', 'c', 'v', 'b', 'n', 'm', '&', '=', '%'],
];

type IptvView = 'categories' | 'items';

interface CategoriesPayload {
  totalCount: number;
  categories: IptvCategory[];
  userPlaylists?: UserPlaylistSource[];
}

export const IptvScreen = forwardRef<IptvScreenHandle, IptvScreenProps>(function IptvScreen(
  {
    theme,
    themeIndex,
    language,
    locationLabel,
    toast,
    notify,
    onBackHome,
    onPlayItem,
  },
  ref
) {
  const [view, setView] = useState<IptvView>('categories');

  const [categories, setCategories] = useState<IptvCategory[]>([]);
  const [totalSourceCount, setTotalSourceCount] = useState<number>(0);
  const [userPlaylists, setUserPlaylists] = useState<UserPlaylistSource[]>([]);
  const [catSelected, setCatSelected] = useState<number>(0);
  const [catLoading, setCatLoading] = useState<boolean>(false);

  const itemsCacheRef = useRef<Map<string, IptvChannel[]>>(new Map());
  const [activeCategory, setActiveCategory] = useState<IptvCategory | null>(null);
  const [items, setItems] = useState<IptvChannel[]>([]);
  const [itemSelected, setItemSelected] = useState<number>(0);
  const [itemsLoading, setItemsLoading] = useState<boolean>(false);
  const [itemQuery, setItemQuery] = useState<string>('');
  const [visibleChunk, setVisibleChunk] = useState<number>(120);
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  // User IPTV keyboard modal & file upload
  const [showKbModal, setShowKbModal] = useState<boolean>(false);
  const [kbName, setKbName] = useState<string>('');
  const [kbUrl, setKbUrl] = useState<string>('https://');
  const [kbSaving, setKbSaving] = useState<boolean>(false);
  const [kbError, setKbError] = useState<string | null>(null);
  const fileUploadRef = useRef<HTMLInputElement | null>(null);

  // Persistent IPTV Favorites (top-pinned with ★ badge)
  const [iptvFavs, setIptvFavs] = useState<Record<string, boolean>>(() => {
    try {
      const raw = localStorage.getItem('kp_iptv_favs');
      return raw ? (JSON.parse(raw) as Record<string, boolean>) : {};
    } catch {
      return {};
    }
  });

  const favKey = useCallback((ch: IptvChannel) => ch.url || `${ch.group}:${ch.name}`, []);

  const toggleIptvFavorite = useCallback(
    (ch: IptvChannel | undefined) => {
      if (!ch) return;
      const key = favKey(ch);
      setIptvFavs((prev) => {
        const next = { ...prev };
        const added = !next[key];
        if (added) next[key] = true;
        else delete next[key];
        try {
          localStorage.setItem('kp_iptv_favs', JSON.stringify(next));
        } catch {
          // Ignore storage quota errors
        }
        notify(added ? `★ Favoritado: ${ch.name}` : `Removido dos favoritos: ${ch.name}`);
        return next;
      });
    },
    [favKey, notify]
  );

  const loadCategories = useCallback(async (force = false) => {
    setCatLoading(true);
    try {
      const r = await fetch(`/api/iptv/categories?source=usuario${force ? '&refresh=1' : ''}`);
      const d = (await r.json()) as CategoriesPayload;
      setCategories(Array.isArray(d.categories) ? d.categories : []);
      setTotalSourceCount(Number(d.totalCount ?? 0));
      setUserPlaylists(Array.isArray(d.userPlaylists) ? d.userPlaylists : []);
    } catch {
      setCategories([]);
      setTotalSourceCount(0);
      setUserPlaylists([]);
    } finally {
      setCatLoading(false);
    }
  }, []);

  useEffect(() => {
    setView('categories');
    setCatSelected(0);
    setActiveCategory(null);
    setItemQuery('');
    void loadCategories(true);
  }, [loadCategories]);

  const openCategory = useCallback(
    async (cat: IptvCategory, force = false, initialQuery = '') => {
      const cacheKey = `usuario:${cat.id}`;
      setActiveCategory(cat);
      setItemSelected(0);
      setItemQuery(initialQuery);
      setVisibleChunk(120);
      setView('items');

      const cached = itemsCacheRef.current.get(cacheKey);
      if (!force && cached) {
        setItems(cached);
        setItemsLoading(false);
        return;
      }
      setItems([]);
      setItemsLoading(true);
      try {
        const r = await fetch(
          `/api/iptv/items?source=usuario&category=${encodeURIComponent(cat.id)}${force ? '&refresh=1' : ''}`
        );
        const d = (await r.json()) as { items?: IptvChannel[] };
        const list = Array.isArray(d.items) ? d.items : [];
        itemsCacheRef.current.set(cacheKey, list);
        setItems(list);
      } catch {
        setItems([]);
      } finally {
        setItemsLoading(false);
      }
    },
    []
  );

  const filteredItems = useMemo(() => {
    const q = itemQuery.trim().toLowerCase();
    const base = !q
      ? items
      : items.filter(
          (it) =>
            it.name.toLowerCase().includes(q) ||
            it.group.toLowerCase().includes(q) ||
            it.id.toLowerCase().includes(q)
        );
    const pinned: IptvChannel[] = [];
    const rest: IptvChannel[] = [];
    for (const it of base) {
      if (iptvFavs[favKey(it)]) pinned.push(it);
      else rest.push(it);
    }
    return pinned.length > 0 ? [...pinned, ...rest] : base;
  }, [items, itemQuery, iptvFavs, favKey]);

  useEffect(() => {
    if (itemSelected >= filteredItems.length && filteredItems.length > 0) {
      setItemSelected(filteredItems.length - 1);
    }
    if (itemSelected >= visibleChunk - 20) {
      setVisibleChunk((c) => Math.max(c, itemSelected + 80));
    }
  }, [itemSelected, filteredItems.length, visibleChunk]);

  const activateItem = useCallback(
    (item: IptvChannel | undefined) => {
      if (!item || !item.url) {
        notify(tr('Nenhum item encontrado', language));
        return;
      }
      onPlayItem(item, 'Meus Links IPTV');
    },
    [language, notify, onPlayItem]
  );

  // User IPTV URL save via keyboard
  const handleSaveUserUrl = useCallback(async () => {
    const trimmed = kbUrl.trim();
    if (!/^https?:\/\/\S+$/i.test(trimmed)) {
      setKbError('Informe uma URL válida começando com http:// ou https://');
      return;
    }
    setKbSaving(true);
    setKbError(null);
    try {
      const r = await fetch('/api/iptv/user/url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: kbName.trim(), url: trimmed }),
      });
      const d = (await r.json()) as { ok?: boolean; error?: string };
      if (!r.ok || !d.ok) {
        setKbError(d.error || 'Não foi possível salvar a URL.');
        return;
      }
      setShowKbModal(false);
      setKbName('');
      setKbUrl('https://');
      itemsCacheRef.current.clear();
      notify(tr('Lista salva com sucesso', language));
      await loadCategories(true);
    } catch {
      setKbError('Erro de conexão ao salvar.');
    } finally {
      setKbSaving(false);
    }
  }, [kbName, kbUrl, language, loadCategories, notify]);

  const handleUploadUserFile = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      const file = files[0];
      try {
        const content = await file.text();
        const r = await fetch('/api/iptv/user/upload', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ filename: file.name, content }),
        });
        const d = (await r.json()) as { ok?: boolean; error?: string };
        if (!r.ok || !d.ok) {
          notify(d.error || 'Falha ao importar arquivo');
          return;
        }
        itemsCacheRef.current.clear();
        notify(tr('Lista salva com sucesso', language));
        await loadCategories(true);
      } catch {
        notify('Falha ao ler arquivo');
      } finally {
        if (fileUploadRef.current) fileUploadRef.current.value = '';
      }
    },
    [language, loadCategories, notify]
  );

  const handleRemoveUserPlaylist = useCallback(
    async (pl: UserPlaylistSource) => {
      try {
        const r = await fetch('/api/iptv/user', {
          method: 'DELETE',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ kind: pl.kind, target: pl.target }),
        });
        if (r.ok) {
          itemsCacheRef.current.clear();
          notify(tr('Lista removida', language));
          await loadCategories(true);
        }
      } catch {
        // Ignore
      }
    },
    [language, loadCategories, notify]
  );

  // R36S D-pad / button navigation handler + contextual Options hooks
  useImperativeHandle(
    ref,
    () => ({
      focusSearch: () => {
        if (view === 'items') {
          window.setTimeout(() => searchInputRef.current?.focus(), 60);
        } else {
          const allCat = categories.find((c) => c.id === 'all') ?? categories[0];
          if (allCat) {
            void openCategory(allCat, false, '').then(() => {
              window.setTimeout(() => searchInputRef.current?.focus(), 80);
            });
          } else {
            setKbError(null);
            setShowKbModal(true);
          }
        }
      },
      refreshCurrent: () => {
        if (view === 'items' && activeCategory) {
          void openCategory(activeCategory, true, itemQuery);
        } else {
          itemsCacheRef.current.clear();
          void loadCategories(true);
        }
      },
      openAddUrl: () => {
        setKbError(null);
        setShowKbModal(true);
      },
      handleButton: (btn: R36SButton) => {
        if (showKbModal) {
          if (btn === 'A') setShowKbModal(false);
          return;
        }

        if (btn === 'X') {
          if (view === 'items' && filteredItems[itemSelected]) {
            toggleIptvFavorite(filteredItems[itemSelected]);
          } else {
            setKbError(null);
            setShowKbModal(true);
          }
          return;
        }

        if (view === 'categories') {
          if (btn === 'A') {
            onBackHome();
          } else if (btn === 'UP' && categories.length > 0) {
            setCatSelected((i) => (i + categories.length - 1) % categories.length);
          } else if (btn === 'DOWN' && categories.length > 0) {
            setCatSelected((i) => (i + 1) % categories.length);
          } else if (btn === 'B') {
            if (categories[catSelected]) {
              void openCategory(categories[catSelected], false);
            } else {
              setKbError(null);
              setShowKbModal(true);
            }
          } else if (btn === 'Y') {
            itemsCacheRef.current.clear();
            void loadCategories(true);
          }
          return;
        }

        // view === 'items'
        const len = filteredItems.length;
        if (btn === 'A') {
          setView('categories');
        } else if (btn === 'UP' && len > 0) {
          setItemSelected((i) => (i + len - 1) % len);
        } else if (btn === 'DOWN' && len > 0) {
          setItemSelected((i) => (i + 1) % len);
        } else if (btn === 'B' && len > 0) {
          activateItem(filteredItems[itemSelected]);
        } else if (btn === 'Y' && activeCategory) {
          void openCategory(activeCategory, true);
        }
      },
    }),
    [
      showKbModal,
      view,
      categories,
      catSelected,
      itemQuery,
      filteredItems,
      itemSelected,
      activeCategory,
      onBackHome,
      openCategory,
      loadCategories,
      activateItem,
      toggleIptvFavorite,
    ]
  );

  const selectedItem = filteredItems[itemSelected];
  const visibleItems = filteredItems.slice(0, visibleChunk);

  return (
    <div className="w-full h-full relative overflow-hidden flex flex-col">
      <ModernBackdrop theme={theme} />
      <HeaderBar theme={theme} section={tr('IPTV', language)} location={locationLabel} />

      <input
        ref={fileUploadRef}
        type="file"
        accept=".m3u,.m3u8,.txt"
        className="hidden"
        onChange={(e) => handleUploadUserFile(e.target.files)}
      />

      {/* Title + User Link Controls Header */}
      <div className="relative z-10 px-4 pt-2 flex flex-wrap items-center justify-between gap-2 shrink-0">
        <div className="flex flex-col leading-tight min-w-0">
          <div className="flex items-baseline gap-2">
            <span style={{ color: theme.text }} className="text-[17px] @min-[520px]:text-[19px] font-extrabold truncate">
              Meus Links IPTV
            </span>
            {totalSourceCount > 0 && (
              <span style={{ color: theme.accent }} className="text-[11px] font-bold shrink-0">
                {totalSourceCount.toLocaleString('pt-BR')}
              </span>
            )}
          </div>
          <span style={{ color: theme.dim }} className="text-[9.5px] truncate mt-0.5 hidden @min-[480px]:block">
            Adicione links (.m3u / .m3u8 / stream direto) ou arquivos em iptv_usuario/
          </span>
        </div>

        <div className="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            onClick={() => {
              setKbError(null);
              setShowKbModal(true);
            }}
            style={{
              ...modernPillStyle(theme, true),
              height: 28,
              paddingLeft: 12,
              paddingRight: 12,
            }}
            className="text-[10.5px] @min-[520px]:text-[11px] font-extrabold cursor-pointer transition-all"
          >
            + Adicionar URL / Link
          </button>
          <button
            type="button"
            onClick={() => fileUploadRef.current?.click()}
            style={{
              ...modernCardStyle(theme, false, 10),
              height: 28,
              paddingLeft: 10,
              paddingRight: 10,
              color: theme.text,
            }}
            className="text-[10.5px] @min-[520px]:text-[11px] font-bold cursor-pointer transition-all"
          >
            + {tr('Arquivo (.m3u)', language)}
          </button>
        </div>
      </div>

      {/* ==================== STEP 1: USER GROUPS / PLAYLISTS VIEW ==================== */}
      {view === 'categories' && (
        <div className="relative z-10 flex-1 min-h-0 px-4 pt-2 pb-3 flex flex-col">
          {userPlaylists.length > 0 && (
            <div className="mb-2 flex items-center gap-1.5 overflow-x-auto pb-0.5 shrink-0">
              {userPlaylists.map((pl) => (
                <div
                  key={`${pl.kind}:${pl.target}`}
                  style={{
                    backgroundColor: rgbToRgba(theme.elevated, 0.9),
                    border: `1px solid ${themeHairline(theme)}`,
                    color: theme.text,
                  }}
                  className="flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] shrink-0"
                >
                  <span style={{ color: theme.accent }} className="font-bold uppercase text-[9px]">
                    {pl.kind === 'url' ? 'URL' : 'M3U'}
                  </span>
                  <span className="max-w-[160px] truncate font-medium">{pl.name}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveUserPlaylist(pl)}
                    style={{ color: theme.muted }}
                    className="hover:opacity-100 opacity-75 font-bold cursor-pointer pl-0.5"
                    title="Remover"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          )}

          {catLoading ? (
            <div className="flex-1 flex flex-col items-center justify-center">
              <div style={{ color: theme.accent }} className="text-[16px] font-bold">
                {tr('Carregando categorias...', language)}
              </div>
            </div>
          ) : categories.length === 0 || totalSourceCount === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center px-6 gap-2.5">
              <div style={{ color: theme.text }} className="text-[16px] font-extrabold">
                Nenhum link IPTV adicionado
              </div>
              <div style={{ color: theme.muted }} className="text-[12px] max-w-[460px] leading-relaxed">
                O KPlayer não inclui catálogos prontos. Cole um link direto (.m3u, .m3u8 ou stream de vídeo) pelo teclado virtual ou importe um arquivo local em <code className="font-mono">iptv_usuario/</code>.
              </div>
              <button
                type="button"
                onClick={() => {
                  setKbError(null);
                  setShowKbModal(true);
                }}
                style={{
                  ...modernPillStyle(theme, true),
                  height: 32,
                  paddingLeft: 14,
                  paddingRight: 14,
                }}
                className="text-[11.5px] font-extrabold cursor-pointer mt-1"
              >
                + Adicionar URL / Link Agora
              </button>
            </div>
          ) : (
            <div className="flex-1 min-h-0 overflow-y-auto kp-scroll pr-1 grid grid-cols-1 @min-[480px]:grid-cols-2 @min-[860px]:grid-cols-3 gap-2 content-start">
              {categories.map((cat, idx) => {
                const focus = idx === catSelected;
                return (
                  <button
                    key={cat.id}
                    type="button"
                    onMouseEnter={() => setCatSelected(idx)}
                    onClick={() => openCategory(cat, false)}
                    style={{
                      ...modernCardStyle(theme, focus, 11),
                      height: 50,
                    }}
                    className="w-full px-3.5 flex items-center justify-between text-left cursor-pointer transition-all"
                  >
                    <div className="min-w-0 pr-2">
                      <div
                        style={{ color: focus ? theme.accent : theme.text }}
                        className="text-[14.5px] font-extrabold truncate"
                      >
                        {cat.name}
                      </div>
                      <div style={{ color: theme.muted }} className="text-[10.5px] truncate">
                        {cat.section}
                      </div>
                    </div>
                    <span
                      style={{
                        color: focus ? theme.bg : theme.accent,
                        backgroundColor: focus ? theme.accent : rgbToRgba(theme.accent, 0.14),
                      }}
                      className="text-[12px] font-extrabold px-2.5 py-0.5 rounded-md shrink-0"
                    >
                      {cat.count.toLocaleString('pt-BR')}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ==================== STEP 2: ITEMS IN CATEGORY ==================== */}
      {view === 'items' && (
        <div className="relative z-10 flex-1 min-h-0 px-4 pt-2 pb-3 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2 shrink-0">
            <div className="flex items-center gap-2 min-w-0">
              <button
                type="button"
                onClick={() => setView('categories')}
                style={{
                  backgroundColor: rgbToRgba(theme.elevated, 0.9),
                  color: theme.text,
                  border: `1px solid ${themeHairline(theme)}`,
                }}
                className="px-2.5 py-1 rounded-lg text-[12px] font-bold cursor-pointer shrink-0"
              >
                ← {tr('Categorias', language)}
              </button>
              <span style={{ color: theme.accent }} className="text-[14px] font-extrabold truncate">
                {activeCategory?.name}
              </span>
              <span style={{ color: theme.muted }} className="text-[12px] shrink-0">
                ({filteredItems.length.toLocaleString('pt-BR')})
              </span>
            </div>
            <div className="flex items-center gap-1.5 w-full @min-[480px]:w-auto">
              <input
                ref={searchInputRef}
                type="text"
                value={itemQuery}
                onChange={(e) => {
                  setItemQuery(e.target.value);
                  setItemSelected(0);
                  setVisibleChunk(120);
                }}
                placeholder="Filtrar canais da sua lista..."
                style={{
                  backgroundColor: rgbToRgba(theme.elevated, 0.95),
                  color: theme.text,
                  border: `1px solid ${itemQuery ? theme.accent : themeHairline(theme)}`,
                }}
                className="flex-1 @min-[480px]:w-[210px] @min-[760px]:w-[260px] px-3 py-1.5 rounded-lg text-[12.5px] outline-none"
              />
              {itemQuery && (
                <button
                  type="button"
                  onClick={() => setItemQuery('')}
                  style={{
                    backgroundColor: rgbToRgba(theme.elevated, 0.9),
                    color: theme.muted,
                    border: `1px solid ${themeHairline(theme)}`,
                  }}
                  className="px-2.5 py-1.5 rounded-lg text-[12px] font-bold cursor-pointer"
                  title="Limpar pesquisa"
                >
                  ×
                </button>
              )}
            </div>
          </div>

          {itemsLoading ? (
            <div className="flex-1 flex flex-col items-center justify-center">
              <div style={{ color: theme.accent }} className="text-[16px] font-bold">
                {tr('Carregando lista...', language)}
              </div>
            </div>
          ) : filteredItems.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center">
              <div style={{ color: theme.muted }} className="text-[16px] font-bold">
                {tr('Nenhum item encontrado', language)}
              </div>
            </div>
          ) : (
            <div className="flex-1 min-h-0 flex flex-col @min-[540px]:flex-row gap-2.5 overflow-hidden">
              <div
                style={{
                  ...modernPanelStyle(theme, 14),
                }}
                className="p-2.5 @min-[540px]:p-3 flex flex-row @min-[540px]:flex-col items-center gap-2.5 @min-[540px]:gap-0 @min-[540px]:w-[196px] @min-[820px]:w-[230px] @min-[540px]:h-full shrink-0"
              >
                <div
                  style={{ backgroundColor: theme.elevated }}
                  className="w-[62px] h-[48px] @min-[540px]:w-full @min-[540px]:max-w-[164px] @min-[540px]:h-[112px] rounded-lg flex items-center justify-center overflow-hidden p-1 shrink-0"
                >
                  {selectedItem?.logo ? (
                    <img
                      src={selectedItem.logo}
                      alt=""
                      className="max-w-full max-h-full object-contain rounded"
                    />
                  ) : (
                    <span style={{ color: theme.muted }} className="text-[10px] @min-[540px]:text-[12px] text-center">
                      {tr('Sem imagem', language)}
                    </span>
                  )}
                </div>

                <div className="min-w-0 flex-1 @min-[540px]:flex-none @min-[540px]:w-full @min-[540px]:mt-2.5">
                  <div
                    style={{ color: theme.text }}
                    className="text-[12.5px] @min-[540px]:text-[13.5px] font-extrabold @min-[540px]:text-center leading-tight line-clamp-2 @min-[540px]:line-clamp-3 w-full"
                  >
                    {selectedItem?.name}
                  </div>
                  <div style={{ color: theme.accent }} className="text-[10.5px] font-bold truncate @min-[540px]:hidden mt-0.5">
                    {selectedItem?.group || selectedItem?.id || '--'}
                  </div>
                </div>

                <div className="hidden @min-[540px]:block mt-auto w-full space-y-1.5 pt-2">
                  <div>
                    <div style={{ color: theme.muted }} className="text-[10px]">
                      {tr('Categoria', language)}
                    </div>
                    <div style={{ color: theme.text }} className="text-[11.5px] font-semibold truncate">
                      {selectedItem?.group || '--'}
                    </div>
                  </div>
                  <div>
                    <div style={{ color: theme.muted }} className="text-[10px]">
                      {tr('Detalhes', language)}
                    </div>
                    <div style={{ color: theme.accent }} className="text-[11px] font-bold truncate">
                      {selectedItem?.id || '--'}
                    </div>
                  </div>
                </div>

                <div className="flex @min-[540px]:flex-col gap-1.5 shrink-0 @min-[540px]:w-full @min-[540px]:mt-2">
                  <button
                    type="button"
                    onClick={() => activateItem(selectedItem)}
                    style={{
                      ...modernPillStyle(theme, true),
                      height: 28,
                    }}
                    className="px-3 @min-[540px]:w-full text-[11px] font-extrabold cursor-pointer shrink-0"
                  >
                    {tr('Assistir', language)}
                  </button>
                </div>
              </div>

              <div className="flex-1 min-h-0 overflow-y-auto kp-scroll pr-1 space-y-1.5">
                {visibleItems.map((ch, idx) => {
                  const focus = idx === itemSelected;
                  return (
                    <div
                      key={`${ch.name}-${idx}`}
                      onMouseEnter={() => setItemSelected(idx)}
                      onClick={() => activateItem(ch)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          activateItem(ch);
                        }
                      }}
                      style={{
                        ...modernCardStyle(theme, focus, 10),
                        minHeight: 40,
                      }}
                      className="w-full px-3 py-1.5 flex items-center gap-2.5 text-left cursor-pointer transition-all"
                    >
                      <span
                        style={{ color: focus ? theme.accent : theme.muted }}
                        className="text-[11px] font-bold w-7 shrink-0 tabular-nums"
                      >
                        {idx + 1}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div style={{ color: theme.text }} className="text-[13px] font-bold truncate flex items-center gap-1.5">
                          {iptvFavs[favKey(ch)] && (
                            <span style={{ color: theme.accent }} className="shrink-0" title="Favorito fixado no topo">
                              ★
                            </span>
                          )}
                          <span className="truncate">{ch.name}</span>
                        </div>
                        <div style={{ color: theme.muted }} className="text-[9.5px] truncate">
                          {ch.id || ch.group}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          toggleIptvFavorite(ch);
                        }}
                        style={{
                          color: iptvFavs[favKey(ch)] ? theme.accent : theme.muted,
                        }}
                        className="px-1.5 py-1 text-[13px] leading-none shrink-0 cursor-pointer hover:brightness-125"
                        title={iptvFavs[favKey(ch)] ? 'Remover favorito (X)' : 'Favoritar e fixar no topo (X)'}
                      >
                        {iptvFavs[favKey(ch)] ? '★' : '☆'}
                      </button>
                    </div>
                  );
                })}
                {visibleItems.length < filteredItems.length && (
                  <button
                    type="button"
                    onClick={() => setVisibleChunk((c) => c + 200)}
                    style={{
                      ...modernCardStyle(theme, false, 10),
                      height: 36,
                      color: theme.accent,
                    }}
                    className="w-full text-[11px] font-bold cursor-pointer"
                  >
                    Carregar mais ({visibleItems.length.toLocaleString('pt-BR')} de{' '}
                    {filteredItems.length.toLocaleString('pt-BR')})
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== VIRTUAL KEYBOARD MODAL (IPTV DO USUÁRIO) ==================== */}
      {showKbModal && (
        <div
          style={{ backgroundColor: 'rgba(6, 9, 13, 0.88)' }}
          className="absolute inset-0 z-30 flex items-center justify-center p-3 sm:p-4"
        >
          <div
            style={{
              ...modernPanelStyle(theme, 14),
            }}
            className="w-full max-w-[600px] max-h-full overflow-y-auto p-3.5 flex flex-col gap-2"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div style={{ color: theme.text }} className="text-[14px] @min-[520px]:text-[15px] font-extrabold truncate">
                  {tr('Teclado IPTV', language)} — Meus Links IPTV
                </div>
                <div style={{ color: theme.muted }} className="text-[10.5px]">
                  Cole um link .m3u / .m3u8 ou stream direto (salva em iptv_usuario/playlists.txt)
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowKbModal(false)}
                style={{ color: theme.muted }}
                className="text-[16px] font-bold px-2 cursor-pointer shrink-0"
              >
                ×
              </button>
            </div>

            <div className="grid grid-cols-1 @min-[460px]:grid-cols-3 gap-2">
              <input
                type="text"
                value={kbName}
                onChange={(e) => setKbName(e.target.value)}
                placeholder="Nome (opcional)"
                style={{
                  backgroundColor: theme.elevated,
                  color: theme.text,
                  border: `1px solid ${themeHairline(theme)}`,
                }}
                className="px-2.5 py-1.5 rounded-lg text-[11.5px] outline-none"
              />
              <input
                type="text"
                value={kbUrl}
                onChange={(e) => setKbUrl(e.target.value)}
                placeholder="https://exemplo.com/lista.m3u8"
                autoFocus
                style={{
                  backgroundColor: theme.elevated,
                  color: theme.accent,
                  border: `1px solid ${rgbToRgba(theme.accent, 0.5)}`,
                }}
                className="@min-[460px]:col-span-2 px-2.5 py-1.5 rounded-lg text-[11.5px] font-mono outline-none"
              />
            </div>

            {kbError && <div className="text-[11px] font-semibold text-red-400">{kbError}</div>}

            <div className="space-y-1">
              {VIRTUAL_KB_ROWS.map((row, rIdx) => (
                <div key={rIdx} className="grid grid-cols-10 gap-1">
                  {row.map((keyVal) => (
                    <button
                      key={keyVal}
                      type="button"
                      onClick={() => setKbUrl((prev) => prev + keyVal)}
                      style={{
                        backgroundColor: theme.elevated,
                        color: theme.text,
                        border: `1px solid ${themeHairline(theme)}`,
                        height: 27,
                      }}
                      className="rounded-md text-[9.5px] @min-[520px]:text-[10.5px] font-bold cursor-pointer hover:opacity-90 active:scale-95 transition-transform truncate px-0.5"
                    >
                      {keyVal}
                    </button>
                  ))}
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setKbUrl((prev) => prev.slice(0, -1))}
                  style={{
                    ...modernCardStyle(theme, false, 8),
                    height: 30,
                    color: theme.text,
                  }}
                  className="px-3 text-[11px] font-bold cursor-pointer"
                >
                  ⌫ {tr('Apagar', language)}
                </button>
                <button
                  type="button"
                  onClick={() => setKbUrl('https://')}
                  style={{
                    ...modernCardStyle(theme, false, 8),
                    height: 30,
                    color: theme.muted,
                  }}
                  className="px-3 text-[11px] font-bold cursor-pointer"
                >
                  {tr('Limpar', language)}
                </button>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowKbModal(false)}
                  style={{
                    ...modernCardStyle(theme, false, 8),
                    height: 30,
                    color: theme.muted,
                  }}
                  className="px-3 text-[11px] font-bold cursor-pointer"
                >
                  {tr('Cancelar', language)}
                </button>
                <button
                  type="button"
                  disabled={kbSaving}
                  onClick={handleSaveUserUrl}
                  style={{
                    ...modernPillStyle(theme, true),
                    height: 30,
                  }}
                  className="px-4 text-[11.5px] font-extrabold cursor-pointer disabled:opacity-60"
                >
                  {kbSaving ? '...' : tr('Salvar', language)}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <FooterBar
        theme={theme}
        themeIndex={themeIndex}
        toast={toast}
        hints={[
          { key: 'DIR', label: tr('Navegar', language) },
          {
            key: 'B',
            label: view === 'categories' ? (categories.length > 0 ? tr('Abrir', language) : '+ Link') : tr('Assistir', language),
          },
          { key: 'X', label: view === 'items' ? 'Favoritar' : '+ Link' },
          { key: 'Y', label: tr('Atualizar', language) },
          {
            key: 'A',
            label: view === 'items' ? tr('Categorias', language) : tr('Voltar', language),
          },
        ]}
      />
    </div>
  );
});
