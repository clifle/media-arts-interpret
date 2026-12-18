import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api.js";

// About / Collections page: explains the two Fundación Telefónica collections
// (Colección de Arte and Patrimonio Tecnológico), how they relate, and why the
// catalogue spans the countries it does.

export default function About() {
  const [meta, setMeta] = useState(null);
  const [patrimonio, setPatrimonio] = useState(null);

  useEffect(() => {
    api.health().then(setMeta).catch(() => {});
    api.patrimonio().then(setPatrimonio).catch(() => {});
  }, []);

  const domains = patrimonio
    ? Object.entries(patrimonio.domains).sort((a, b) => b[1] - a[1])
    : [];

  return (
    <>
      <Link to="/" className="back">← Catalogue</Link>

      <h1 style={{ fontSize: "clamp(28px, 4vw, 44px)", margin: "6px 0 4px" }}>
        The collections, and how they connect
      </h1>
      <p className="body-text" style={{ maxWidth: 760, color: "var(--muted)" }}>
        This catalogue draws on two archives held by Fundación Telefónica and reads
        the media art against the technological heritage that made it possible.
      </p>

      <div className="panel">
        <h3>Colección de Arte — the media artworks</h3>
        <p className="body-text">
          The catalogue's {meta ? meta.artworks : 175} artworks come from Fundación
          Telefónica's <strong>Colección de Arte</strong>, centred on the{" "}
          <strong>VIDA — Art &amp; Artificial Life International Awards</strong>{" "}
          (1999–2014). VIDA was one of the most important prizes for art made with
          artificial-life ideas and technologies: robotics, generative and genetic
          algorithms, cellular automata, A-life, and later biotechnology and data
          networks. A second award category specifically funded new production in
          Spain, Portugal and Ibero-America, which is why the collection reaches well
          beyond any single country.
        </p>
      </div>

      <div className="panel">
        <h3>Patrimonio Tecnológico — the technological heritage</h3>
        <p className="body-text">
          Fundación Telefónica also keeps a <strong>Patrimonio Tecnológico</strong>{" "}
          archive of{" "}
          <strong>{patrimonio ? patrimonio.total.toLocaleString() : "4,899"}</strong>{" "}
          telecommunications and computing objects: telephones, exchanges and
          switches, cables, radios, modems, terminals and more, made by companies
          such as Standard Eléctrica, Ericsson, Siemens, Alcatel and Telettra, from
          the 1850s to the 2010s. It is the material record of a century and a half
          of telecommunications — the infrastructure whose electricity, signals,
          networks and screens the media art then takes up as its medium.
        </p>
        {domains.length > 0 && (
          <div className="related" style={{ marginTop: 8 }}>
            {domains.map(([d, n]) => (
              <span key={d} className="tag">{d} · {n}</span>
            ))}
          </div>
        )}
      </div>

      <div className="panel">
        <h3>Why they belong together</h3>
        <p className="body-text">
          The art and the heritage are two halves of one story. The telephones,
          exchanges and networks of the Patrimonio Tecnológico are not just old
          objects; they are the technical ground that the artworks stand on and
          argue with. A net-art piece presupposes the data networks in the archive;
          a radio or sound work presupposes the broadcast and transmission equipment;
          a robotic or generative work presupposes the computing lineage. Reading the
          two together turns the question from "what does this artwork depict?" to
          "which technology does this artwork inherit, expose or resist?"
        </p>
        <p className="body-text">
          In the <Link to="/graph">Visualisation</Link>, each artwork is linked to a{" "}
          <strong>technology domain</strong> (telephony, data networks, radio,
          computing…) and to a <strong>technological era</strong> (its decade) drawn
          from the Patrimonio archive, so you can trace an artwork back to the
          telecommunications history it comes out of, and move from one artwork to
          others that share the same technological ground.
        </p>
      </div>

      <div className="panel">
        <h3>Which countries, and why</h3>
        <p className="body-text">
          The catalogue spans <strong>{meta ? "about 47" : "about 47"} countries</strong>
          {" "}because of how the source collection is built, not an arbitrary choice.
          VIDA was an <em>international</em> award open to artists worldwide, so the
          strongest artificial-life works of each year came from across Europe, the
          Americas and beyond. On top of that, the award's production grants and
          Fundación Telefónica's own remit concentrate the collection on{" "}
          <strong>Spain and the Ibero-American / Spain-connected world</strong>.
        </p>
        <p className="body-text">
          That is why Spain is by far the largest group, followed by the United
          States, Germany, the United Kingdom, Canada and the Ibero-American
          countries (Mexico, Argentina, Colombia, Brazil, Portugal…). The selection
          here keeps works that are either VIDA entries or otherwise connected to
          Spain — by artist, production, exhibition (ARCO Madrid, Matadero Madrid) or
          collection — which is what the subtitle means by
          "Spain-connected Collections".
        </p>
      </div>
    </>
  );
}
