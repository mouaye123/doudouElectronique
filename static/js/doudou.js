/* ==========================================================================
   Doudou Électronique — Script unique du site (rendu serveur)
   Menu mobile, panneau de filtres mobile, soumission automatique des filtres
   sur ordinateur, quantité sur les cartes produit (stepper + WhatsApp) et
   galerie/quantité de la fiche produit.
   ========================================================================== */
(function (global) {
  'use strict';

  var document = global.document;

  /* ------------------------------ Configuration ---------------------------- */
  var CONFIG = {};
  var sourceConfig = document.getElementById('config-doudou');
  if (sourceConfig) {
    try {
      CONFIG = JSON.parse(sourceConfig.textContent) || {};
    } catch (erreur) {
      CONFIG = {};
    }
  }

  function config(cle, defaut) {
    var valeur = CONFIG[cle];
    return (valeur === undefined || valeur === null || valeur === '') ? defaut : valeur;
  }

  function surDesktop() {
    return global.matchMedia
      ? global.matchMedia('(min-width: 1024px)').matches
      : global.innerWidth >= 1024;
  }

  function mouvementReduit() {
    return Boolean(global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  /* -------------------------------- Utilitaires ----------------------------- */
  var ICONES = {
    moins: '<path d="M5 12h14"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    whatsapp: '<path fill="currentColor" stroke="none" d="M17.5 14.4c-.3-.2-1.7-.9-2-1-.3-.1-.5-.2-.7.2-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.2-1.2-.5-2.3-1.4-.9-.8-1.4-1.7-1.6-2-.2-.3 0-.5.1-.6l.5-.6c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5 0-.2-.7-1.6-.9-2.2-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.5s1 2.9 1.2 3.1c.1.2 2 3.1 4.9 4.3.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.6-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4-.1-.1-.3-.2-.6-.3zM12 2a10 10 0 0 0-8.6 15L2 22l5.2-1.4A10 10 0 1 0 12 2zm0 18.2c-1.6 0-3.2-.4-4.6-1.3l-.3-.2-3.1.8.8-3-.2-.3a8.2 8.2 0 1 1 7.4 4z"/>'
  };

  function icone(nom) {
    var contenu = ICONES[nom] || ICONES.moins;
    return '<svg class="icone" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + contenu + '</svg>';
  }

  function echapper(valeur) {
    return String(valeur === undefined || valeur === null ? '' : valeur)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatPrix(valeur) {
    var nombre = Number(valeur);
    if (!isFinite(nombre)) { return ''; }
    var entier = Math.round(nombre);
    var signe = entier < 0 ? '-' : '';
    var separateur = config('separateur_milliers', ' ');
    var devise = config('devise', 'FCFA');
    var chiffres = String(Math.abs(entier)).replace(/\B(?=(\d{3})+(?!\d))/g, separateur);
    return signe + chiffres + ' ' + devise;
  }

  /* ------------------------ Messages et liens WhatsApp ---------------------- */
  function siteUrl() {
    return String(config('site_url', '')).replace(/\/+$/, '');
  }

  function lienWhatsApp(message) {
    return config('whatsapp_url', 'https://wa.me/' + config('whatsapp', '')) +
      '?text=' + encodeURIComponent(message);
  }

  /* Même texte que boutique.utils.message_produit. */
  function messageProduit(produit, quantite) {
    var qte = Math.max(1, parseInt(quantite, 10) || 1);
    var lignes = [
      'Bonjour ' + config('nom', 'Doudou Électronique') + ',',
      'Je souhaite commander le produit suivant :',
      '',
      'Produit : ' + produit.nom,
      'Référence : ' + produit.slug,
      'Prix unitaire : ' + formatPrix(produit.prix),
      'Quantité : ' + qte,
      'Total indicatif : ' + formatPrix(produit.prix * qte),
      'Lien : ' + siteUrl() + produit.url
    ];
    if (produit.stock <= 0) {
      lignes.push('', 'Le produit est indiqué en rupture de stock : merci de me prévenir dès son retour.');
    }
    lignes.push('', 'Merci de me confirmer la disponibilité et les modalités de commande.');
    return lignes.join('\n');
  }

  function lienProduit(produit, quantite) {
    return lienWhatsApp(messageProduit(produit, quantite));
  }

  /* ------------------------------ Menu mobile ------------------------------ */
  function initialiserMenuMobile() {
    var menu = document.getElementById('menu-mobile');
    var boutonMenu = document.querySelector('.bouton-menu');
    var voile = document.getElementById('voile-menu');
    if (!menu || !boutonMenu) { return; }

    var boutonFermer = menu.querySelector('.menu-mobile__fermer');
    var ouvert = false;

    function focusables() {
      var selecteur = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
      return Array.prototype.slice.call(menu.querySelectorAll(selecteur)).filter(function (element) {
        return element.offsetParent !== null;
      });
    }

    function surTouche(evenement) {
      if (!ouvert) { return; }
      if (evenement.key === 'Escape') {
        evenement.preventDefault();
        fermer(true);
        return;
      }
      if (evenement.key === 'Tab') {
        var liste = focusables();
        if (!liste.length) { return; }
        var premier = liste[0];
        var dernier = liste[liste.length - 1];
        if (evenement.shiftKey && document.activeElement === premier) {
          evenement.preventDefault();
          dernier.focus();
        } else if (!evenement.shiftKey && document.activeElement === dernier) {
          evenement.preventDefault();
          premier.focus();
        }
      }
    }

    function ouvrir() {
      if (ouvert) { return; }
      ouvert = true;
      menu.classList.add('est-ouvert');
      menu.setAttribute('aria-hidden', 'false');
      document.body.classList.add('menu-ouvert');
      boutonMenu.setAttribute('aria-expanded', 'true');
      boutonMenu.setAttribute('aria-label', 'Fermer le menu');
      document.addEventListener('keydown', surTouche);
      global.setTimeout(function () {
        if (boutonFermer) { boutonFermer.focus(); } else { menu.focus(); }
      }, 40);
    }

    function fermer(rendreFocus) {
      if (!ouvert) { return; }
      ouvert = false;
      menu.classList.remove('est-ouvert');
      menu.setAttribute('aria-hidden', 'true');
      document.body.classList.remove('menu-ouvert');
      boutonMenu.setAttribute('aria-expanded', 'false');
      boutonMenu.setAttribute('aria-label', 'Ouvrir le menu');
      document.removeEventListener('keydown', surTouche);
      if (rendreFocus) { boutonMenu.focus(); }
    }

    boutonMenu.addEventListener('click', ouvrir);
    if (boutonFermer) {
      boutonFermer.addEventListener('click', function () { fermer(true); });
    }
    if (voile) {
      voile.addEventListener('click', function () { fermer(true); });
    }
    menu.querySelectorAll('a').forEach(function (lien) {
      lien.addEventListener('click', function () { fermer(false); });
    });
    global.addEventListener('resize', function () {
      if (global.innerWidth >= 1024 && ouvert) { fermer(false); }
    });
  }

  /* ----------------------- Catalogue : filtres et tri ---------------------- */
  function initialiserCatalogue() {
    var formulaire = document.getElementById('formulaire-catalogue');
    if (!formulaire) { return; }

    var filtres = document.getElementById('filtres');
    var boutonFiltres = document.getElementById('bouton-filtres');
    var resultats = document.getElementById('catalogue-resultats');

    /* Panneau de filtres sur mobile */
    if (filtres && boutonFiltres) {
      boutonFiltres.addEventListener('click', function () {
        var seraOuvert = !filtres.classList.contains('filtres--ouverts');
        filtres.classList.toggle('filtres--ouverts', seraOuvert);
        boutonFiltres.setAttribute('aria-expanded', seraOuvert ? 'true' : 'false');
        if (seraOuvert) {
          var premierChamp = filtres.querySelector('input[name="categorie"]') ||
            filtres.querySelector('input, select');
          if (premierChamp) { premierChamp.focus(); }
        }
      });
    }

    /* Sur ordinateur, les listes et cases à cocher appliquent le filtre aussitôt.
       Sur mobile, le bouton « Voir les résultats » (submit) valide le formulaire. */
    formulaire.addEventListener('change', function (evenement) {
      if (!surDesktop()) { return; }
      var cible = evenement.target;
      if (!cible || !cible.matches) { return; }
      if (cible.matches('select, input[type="radio"], input[type="checkbox"]')) {
        if (typeof formulaire.requestSubmit === 'function') {
          formulaire.requestSubmit();
        } else {
          formulaire.submit();
        }
      }
    });

    /* Retour en haut des résultats si la page a été rechargée avec un ancre */
    if (global.location.hash === '#catalogue-resultats' && resultats) {
      resultats.scrollIntoView({ behavior: mouvementReduit() ? 'auto' : 'smooth', block: 'start' });
    }
  }

  /* ------------------- Quantité sur les cartes produit --------------------- */
  function initialiserCartesProduit() {
    document.addEventListener('click', function (evenement) {
      var cible = evenement.target;
      var bouton = cible && cible.closest ? cible.closest('[data-action]') : null;
      if (!bouton) { return; }
      var zone = bouton.closest('[data-achat]');
      if (!zone) { return; }

      var produit = {
        slug: zone.getAttribute('data-produit') || '',
        nom: zone.getAttribute('data-nom') || '',
        prix: Number(zone.getAttribute('data-prix')) || 0,
        stock: Number(zone.getAttribute('data-stock')) || 0,
        url: zone.getAttribute('data-url') || ''
      };
      if (!produit.stock || produit.stock <= 0) { return; }

      var action = bouton.getAttribute('data-action');
      if (action === 'commander') {
        evenement.preventDefault();
        ouvrirStepper(zone, produit);
      } else if (action === 'moins') {
        modifierQuantite(zone, produit, -1);
      } else if (action === 'plus') {
        modifierQuantite(zone, produit, 1);
      }
    });
  }

  function stepperHtml(produit, quantite) {
    var max = Math.max(1, produit.stock);
    var nom = echapper(produit.nom);
    return '' +
      '<div class="carte-produit__stepper" role="group" aria-label="Quantité pour ' + nom + '">' +
        '<button type="button" class="stepper__bouton" data-action="moins" aria-label="Diminuer la quantité"' + (quantite <= 1 ? ' disabled' : '') + '>' + icone('moins') + '</button>' +
        '<output class="stepper__valeur" data-quantite aria-live="polite">' + quantite + '</output>' +
        '<button type="button" class="stepper__bouton" data-action="plus" aria-label="Augmenter la quantité"' + (quantite >= max ? ' disabled' : '') + '>' + icone('plus') + '</button>' +
      '</div>' +
      '<a class="carte-produit__envoyer" data-action="envoyer" href="' + echapper(lienProduit(produit, quantite)) + '" target="_blank" rel="noopener noreferrer" aria-label="Envoyer la commande de ' + nom + ' sur WhatsApp" title="Envoyer sur WhatsApp">' +
        icone('whatsapp') +
      '</a>';
  }

  function ouvrirStepper(zone, produit) {
    zone.innerHTML = stepperHtml(produit, 1);
    var boutonActif = zone.querySelector('.stepper__bouton:not([disabled])');
    if (boutonActif) {
      boutonActif.focus();
    } else {
      var envoyer = zone.querySelector('[data-action="envoyer"]');
      if (envoyer) { envoyer.focus(); }
    }
  }

  function modifierQuantite(zone, produit, variation) {
    var sortie = zone.querySelector('[data-quantite]');
    var actuelle = parseInt(sortie ? sortie.textContent : '1', 10) || 1;
    var max = Math.max(1, produit.stock);
    var nouvelle = Math.min(max, Math.max(1, actuelle + variation));
    if (sortie) { sortie.textContent = String(nouvelle); }
    var envoyer = zone.querySelector('[data-action="envoyer"]');
    if (envoyer) { envoyer.href = lienProduit(produit, nouvelle); }
    var moins = zone.querySelector('[data-action="moins"]');
    var plus = zone.querySelector('[data-action="plus"]');
    if (moins) { moins.disabled = nouvelle <= 1; }
    if (plus) { plus.disabled = nouvelle >= max; }
  }

  /* --------------------- Fiche produit : galerie et quantité --------------- */
  function initialiserFicheProduit() {
    var champQuantite = document.getElementById('quantite');
    if (!champQuantite && !document.getElementById('galerie-image')) { return; }

    var sourceDonnees = document.getElementById('produit-donnees');
    var produit = null;
    if (sourceDonnees) {
      try {
        produit = JSON.parse(sourceDonnees.textContent) || null;
      } catch (erreur) {
        produit = null;
      }
    }
    if (produit) {
      produit.prix = Number(produit.prix) || 0;
      produit.stock = Number(produit.stock) || 0;
      produit.quantite_max = Math.max(1, parseInt(produit.quantite_max, 10) || (produit.stock > 0 ? produit.stock : 10));
    }

    /* Galerie */
    var imagePrincipale = document.getElementById('galerie-image');
    var vignettes = document.querySelectorAll('.galerie__vignette');
    if (imagePrincipale && vignettes.length) {
      vignettes.forEach(function (vignette) {
        vignette.addEventListener('click', function () {
          var src = vignette.getAttribute('data-image');
          if (!src) { return; }
          imagePrincipale.src = src;
          var alt = vignette.getAttribute('data-alt');
          if (alt) { imagePrincipale.alt = alt; }
          vignettes.forEach(function (autre) {
            var actif = autre === vignette;
            autre.classList.toggle('est-active', actif);
            autre.setAttribute('aria-pressed', actif ? 'true' : 'false');
          });
        });
      });
    }

    /* Quantité, total et lien WhatsApp */
    if (!champQuantite || !produit) { return; }

    var boutonMoins = document.getElementById('quantite-moins');
    var boutonPlus = document.getElementById('quantite-plus');
    var totalProduit = document.getElementById('total-produit');
    var lienWhatsApp = document.getElementById('whatsapp-produit');
    var quantiteMax = produit.quantite_max;
    var quantite = 1;

    function mettreAJourQuantite(nouvelleValeur) {
      var valeur = parseInt(nouvelleValeur, 10);
      if (!isFinite(valeur) || valeur < 1) { valeur = 1; }
      if (valeur > quantiteMax) { valeur = quantiteMax; }
      quantite = valeur;
      champQuantite.value = String(quantite);
      if (totalProduit) { totalProduit.textContent = formatPrix(produit.prix * quantite); }
      if (lienWhatsApp) { lienWhatsApp.href = lienProduit(produit, quantite); }
      if (boutonMoins) { boutonMoins.disabled = quantite <= 1; }
      if (boutonPlus) { boutonPlus.disabled = quantite >= quantiteMax; }
    }

    if (boutonMoins) {
      boutonMoins.addEventListener('click', function () { mettreAJourQuantite(quantite - 1); });
    }
    if (boutonPlus) {
      boutonPlus.addEventListener('click', function () { mettreAJourQuantite(quantite + 1); });
    }
    champQuantite.addEventListener('change', function () { mettreAJourQuantite(champQuantite.value); });
    champQuantite.addEventListener('blur', function () { mettreAJourQuantite(champQuantite.value); });

    mettreAJourQuantite(champQuantite.value || 1);
  }

  /* -------------------------------- Démarrage ------------------------------- */
  function demarrer() {
    initialiserMenuMobile();
    initialiserCatalogue();
    initialiserCartesProduit();
    initialiserFicheProduit();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', demarrer);
  } else {
    demarrer();
  }
})(window);
