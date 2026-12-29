import "fake-indexeddb/auto";

// jsdom реализует window.scrollTo как заглушку, которая бросает «Not implemented».
if (typeof window !== "undefined") {
  window.scrollTo = () => {};
}
