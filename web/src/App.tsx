import { useCallback, useEffect, useState } from "react";
import { api, ApiError, clearKey, setKey, type Collection, type Me } from "./api";
import { DocumentsPage } from "./DocumentsPage";
import { ModelsPage } from "./ModelsPage";
import { SearchPage } from "./SearchPage";
import { SignIn } from "./SignIn";

const PAGES = ["Search", "Documents", "Models"] as const;
type PageName = (typeof PAGES)[number];

export function App() {
  const [me, setMe] = useState<Me | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const signIn = useCallback(async (key?: string) => {
    if (key) setKey(key);
    try {
      setMe(await api.me());
      setProblem(null);
    } catch (error) {
      clearKey();
      const missing = error instanceof ApiError && error.status === 401 && !key;
      setProblem(missing ? null : (error as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  // First try without a key: behind a sign-in gateway, the person is already known.
  useEffect(() => void signIn(), [signIn]);

  if (loading) return null;
  return me ? <Workspace me={me} /> : <SignIn problem={problem} onSubmit={signIn} />;
}

function Workspace({ me }: { me: Me }) {
  const [page, setPage] = useState<PageName>("Search");
  const [collections, setCollections] = useState<Collection[]>([]);
  const [collection, setCollection] = useState("documents");

  const refreshCollections = useCallback(async () => {
    const found = await api.collections();
    setCollections(found);
    return found;
  }, []);

  useEffect(() => {
    refreshCollections()
      .then((found) => found.length > 0 && setCollection(found[0].name))
      .catch(() => undefined); // each page shows its own errors
  }, [refreshCollections]);

  const isAdministrator = me.role === "administrator";
  return (
    <>
      <header>
        <img src="/icon.svg" alt="" width="32" height="32" />
        <strong className="brand">cato rag</strong>
        <nav>
          {PAGES.map((name) => (
            <button
              key={name}
              className="tab"
              aria-current={name === page ? "page" : undefined}
              onClick={() => setPage(name)}
            >
              {name}
            </button>
          ))}
        </nav>
        <label className="collection">
          Collection
          <input
            list="collections"
            value={collection}
            onChange={(event) => setCollection(event.target.value.toLowerCase())}
            pattern="[a-z0-9][a-z0-9_\-]*"
          />
          <datalist id="collections">
            {collections.map(({ name }) => (
              <option key={name} value={name} />
            ))}
          </datalist>
        </label>
        <span className="person" title={me.role}>
          {me.name}
        </span>
      </header>
      <main>
        {page === "Search" && <SearchPage collection={collection} canAsk={me.can_ask} />}
        {page === "Documents" && (
          <DocumentsPage
            collection={collection}
            canEdit={isAdministrator}
            onChange={refreshCollections}
          />
        )}
        {page === "Models" && <ModelsPage collection={collection} canEdit={isAdministrator} />}
      </main>
    </>
  );
}
