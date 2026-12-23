/**
 * planet_sim/static/js/branched_menu.js
 * 100% Offline Vanilla JS port of React Bits BranchedMenu.
 * Renders collapsible sections with animated SVG trunk/branch/reach paths
 * and a sliding active-section marker.
 */
(function (global) {
    'use strict';

    const PAD = 4;
    const MARK = 16;

    class BranchedMenu {
        constructor(containerEl, options = {}) {
            this.el = containerEl;
            this.items = options.items || [];
            this.open = new Set(Array.isArray(options.defaultOpen) ? options.defaultOpen : [options.defaultOpen ?? 0]);
            this.active = options.defaultActive || '';
            this.onSelect = options.onSelect || null;
            this.rowHeight = options.rowHeight || 30;
            this.indent = options.indent || 34;
            this.trunk = options.trunk || 14;
            this.radius = options.radius || 9;
            this.headEls = [];
            this.sectionEls = [];
            this.reachPaths = [];
            this.itemBtns = [];
            this._build();
            this._syncUI(false);
        }

        _build() {
            if (!this.el) return;
            this.el.className = 'branched-menu';
            this.el.innerHTML = '';

            this.markerEl = document.createElement('span');
            this.markerEl.className = 'branched-menu__marker';
            this.markerEl.setAttribute('aria-hidden', 'true');
            this.el.appendChild(this.markerEl);

            const r = Math.max(0, Math.min(this.radius, this.rowHeight / 2 - 2, this.indent - this.trunk - 8));
            const endX = Math.max(this.trunk, this.indent - 8);
            const rowY = (k) => PAD + k * this.rowHeight + this.rowHeight / 2;
            const branchPath = (k) => `M ${this.trunk} ${rowY(k) - r} A ${r} ${r} 0 0 0 ${this.trunk + r} ${rowY(k)} H ${endX}`;
            const reachPath = (k) => `M ${this.trunk} 0 V ${rowY(k) - r} A ${r} ${r} 0 0 0 ${this.trunk + r} ${rowY(k)} H ${endX}`;
            const pathLen = (k) => rowY(k) - r + (Math.PI * r) / 2 + (endX - this.trunk - r);

            this.items.forEach((item, i) => {
                const kids = item.children || [];
                const sec = document.createElement('div');
                sec.className = 'branched-menu__section';

                const head = document.createElement('button');
                head.type = 'button';
                head.className = 'branched-menu__head';
                head.innerHTML = `<span>${item.label}</span><span class="branched-menu__chevron" aria-hidden="true">▾</span>`;
                head.addEventListener('click', () => {
                    if (this.open.has(i)) this.open.delete(i);
                    else this.open.add(i);
                    this._syncUI(true);
                });
                sec.appendChild(head);
                this.headEls[i] = head;

                const body = document.createElement('div');
                body.className = 'branched-menu__body';
                const fold = document.createElement('div');
                fold.className = 'branched-menu__fold';
                const tree = document.createElement('div');
                tree.className = 'branched-menu__tree';
                const bodyH = PAD * 2 + kids.length * this.rowHeight;
                tree.style.height = `${bodyH}px`;

                const svgNS = 'http://www.w3.org/2000/svg';
                const svg = document.createElementNS(svgNS, 'svg');
                svg.setAttribute('class', 'branched-menu__lines');
                svg.setAttribute('width', String(this.indent));
                svg.setAttribute('height', String(bodyH));
                svg.setAttribute('aria-hidden', 'true');

                if (kids.length > 0) {
                    const trunkEl = document.createElementNS(svgNS, 'path');
                    trunkEl.setAttribute('class', 'branched-menu__base');
                    trunkEl.setAttribute('d', `M ${this.trunk} 0 V ${rowY(kids.length - 1) - r}`);
                    svg.appendChild(trunkEl);
                }

                kids.forEach((kid, k) => {
                    const base = document.createElementNS(svgNS, 'path');
                    base.setAttribute('class', 'branched-menu__base');
                    base.setAttribute('d', branchPath(k));
                    svg.appendChild(base);
                });

                kids.forEach((kid, k) => {
                    const reach = document.createElementNS(svgNS, 'path');
                    reach.setAttribute('class', 'branched-menu__reach');
                    reach.setAttribute('d', reachPath(k));
                    const len = pathLen(k);
                    reach.style.strokeDasharray = `${len}`;
                    reach.style.strokeDashoffset = `${len}`;
                    svg.appendChild(reach);
                    this.reachPaths.push({ value: kid.value, el: reach, len });
                });

                tree.appendChild(svg);

                kids.forEach((kid) => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    btn.className = 'branched-menu__item';
                    btn.innerHTML = `${kid.icon ? `<span class="branched-menu__icon" aria-hidden="true">${kid.icon}</span>` : ''}<span class="branched-menu__label">${kid.label}</span>`;
                    btn.addEventListener('click', () => this.select(kid.value, kid));
                    tree.appendChild(btn);
                    this.itemBtns.push({ value: kid.value, sectionIdx: i, el: btn });
                });

                fold.appendChild(tree);
                body.appendChild(fold);
                sec.appendChild(body);
                this.el.appendChild(sec);
                this.sectionEls[i] = sec;
            });
        }

        select(value, item = null) {
            this.active = value;
            const match = this.itemBtns.find(b => b.value === value);
            if (match) this.open.add(match.sectionIdx);
            this._syncUI(true);
            if (this.onSelect) this.onSelect(value, item);
        }

        _syncUI(glide = true) {
            this.sectionEls.forEach((sec, i) => {
                if (this.open.has(i)) sec.setAttribute('data-open', '');
                else sec.removeAttribute('data-open');
            });

            this.itemBtns.forEach((b) => {
                if (b.value === this.active) b.el.setAttribute('data-active', '');
                else b.el.removeAttribute('data-active');
            });

            this.reachPaths.forEach((rp) => {
                rp.el.style.strokeDashoffset = rp.value === this.active ? '0' : `${rp.len}`;
            });

            const activeBtn = this.itemBtns.find(b => b.value === this.active);
            const activeSection = activeBtn ? activeBtn.sectionIdx : -1;
            const markerShown = activeSection >= 0 && this.open.has(activeSection);
            const headEl = this.headEls[activeSection];
            if (this.markerEl) {
                if (!glide) this.markerEl.style.transition = 'none';
                if (markerShown && headEl) {
                    this.markerEl.style.top = `${headEl.offsetTop + (headEl.offsetHeight - MARK) / 2}px`;
                }
                this.markerEl.toggleAttribute('data-on', Boolean(markerShown && headEl));
                if (!glide) {
                    void this.markerEl.offsetHeight;
                    this.markerEl.style.transition = '';
                }
            }
        }
    }

    global.BranchedMenu = BranchedMenu;
})(window);
