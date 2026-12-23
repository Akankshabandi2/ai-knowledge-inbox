import { useEffect, useState, useCallback } from "react";
import AddItemForm from "./components/AddItemForm.jsx";
import ItemsList from "./components/ItemsList.jsx";
import AskQuestion from "./components/AskQuestion.jsx";
import { getItems } from "./api.js";

export default function App() {
  const [items, setItems] = useState([]);
  const [loadingItems, setLoadingItems] = useState(true);

  const refreshItems = useCallback(() => {
    setLoadingItems(true);
    getItems()
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoadingItems(false));
  }, []);

  useEffect(() => {
    refreshItems();
  }, [refreshItems]);

  return (
    <div className="app">
      <h1>AI Knowledge Inbox</h1>
      <p className="subtitle">Save notes or URLs, then ask questions over them (RAG).</p>

      <AddItemForm onIngested={refreshItems} />
      <ItemsList items={items} loading={loadingItems} />
      <AskQuestion />
    </div>
  );
}
