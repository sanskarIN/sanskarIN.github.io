"use strict";
// A short seasonal greeting. No stored state, external assets or page interaction lock.
(() => {
    const now = new Date();
    if (now.getFullYear() !== 2027 || now.getMonth() !== 0 || now.getDate() > 7)
        return;
    const template = document.querySelector("#new-year-template");
    if (!template || location.hash)
        return;
    const greeting = template.content.firstElementChild.cloneNode(true);
    const canvas = greeting.querySelector("canvas");
    const ctx = canvas.getContext("2d");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const controls = greeting.querySelector(".ny-actions");
    const lifetime = new AbortController();
    const options = { signal: lifetime.signal };
    let start = 0;
    let frame = 0;
    let timer = 0;
    let resting = false;
    let width = 0;
    let height = 0;
    // Each ray retains its own angle, speed and twinkle phase across frames.
    const rays = Array.from({ length: 112 }, (_, i) => {
        const angle = i * Math.PI / 56 + Math.random() * .04;
        const speed = .36 + .7 * Math.sqrt(Math.random());
        return { x: Math.cos(angle) * speed, y: Math.sin(angle) * speed, phase: Math.random() * 6.28 };
    });
    function burst(x, y, radius, age, color) {
        if (!ctx || age < 0 || age >= 1)
            return;
        ctx.save();
        ctx.translate(x * width, y * height);
        ctx.globalCompositeOperation = "lighter";
        const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, radius);
        glow.addColorStop(0, color + "65");
        glow.addColorStop(.55, color + "15");
        glow.addColorStop(1, color + "00");
        ctx.globalAlpha = 1 - age;
        ctx.fillStyle = glow;
        ctx.fillRect(-radius, -radius, radius * 2, radius * 2);
        ctx.fillStyle = color;
        const distance = radius * (1 - Math.exp(-4 * age));
        for (const ray of rays) {
            const light = (.74 + .26 * Math.sin(ray.phase + age * 33)) * (1 - age * age);
            for (let step = 0; step < 16; step++) {
                const t = age * (1 - step / 23);
                const d = distance * (1 - step * .028);
                const px = ray.x * d;
                const py = ray.y * d + radius * .46 * t * t;
                const size = step ? 1.2 : 2.4;
                ctx.globalAlpha = light * (1 - step / 16);
                ctx.fillRect(px, py, size, size);
                if (!step && ray.phase > 5.5) {
                    ctx.fillRect(px - 3, py + 1, 9, .7);
                    ctx.fillRect(px + 1, py - 3, .7, 9);
                }
            }
        }
        ctx.restore();
    }
    function draw(time) {
        if (!ctx || resting)
            return;
        const t = reduced.matches ? .38 : Math.max(0, time - start) / 1000;
        const r = Math.min(width, height);
        const narrow = width < height;
        ctx.clearRect(0, 0, width, height);
        burst(.18, .21, r * .34, (t + .5) / 3, "#3af8df");
        burst(.84, .73, r * .29, (t + .28) / 2.6, "#ffb039");
        burst(.8, .18, r * .21, (t - .15) / 2, "#bb93ff");
        burst(.14, .74, r * .24, (t - .86) / 2.4, "#ff7795");
        burst(.87, .31, r * .29, (t - 1.72) / 2.75, "#45efff");
        burst(.26, .17, r * .26, (t - 2.3) / 2.5, "#ffd166");
        burst(.66, .82, r * .18, (t - 2.7) / 2.1, "#ff947b");
        // Scatter warm sparks around the lettering, leaving the slogan clear.
        ctx.fillStyle = "#ffe195";
        for (let i = 0; i < 320; i++) {
            const x = width / 2 + Math.sin(i * 73) * r * (narrow ? .39 : .46);
            const y = height / 2 + Math.cos(i * 31) * r * .15;
            ctx.globalAlpha = .45 + .45 * Math.sin(i + t * 4);
            ctx.fillRect(x, y, 1.5, 1.5);
            if (i % 15 === 0) {
                ctx.fillRect(x - 3, y, 7, .8);
                ctx.fillRect(x, y - 3, .8, 7);
            }
        }
        ctx.globalAlpha = 1;
        if (!reduced.matches)
            frame = requestAnimationFrame(draw);
    }
    function fit() {
        if (resting || !ctx)
            return;
        const ratio = Math.min(devicePixelRatio, 2);
        width = canvas.clientWidth;
        height = canvas.clientHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        cancelAnimationFrame(frame);
        draw(performance.now());
    }
    function finish() {
        clearTimeout(timer);
        cancelAnimationFrame(frame);
        resting = true;
        greeting.classList.add("ny-rest");
        timer = window.setTimeout(() => {
            if (!controls.matches(":focus-within, :hover"))
                dismiss();
        }, 15000);
    }
    function dismiss() {
        cancelAnimationFrame(frame);
        clearTimeout(timer);
        lifetime.abort();
        greeting.remove();
    }
    function play() {
        clearTimeout(timer);
        resting = false;
        greeting.classList.remove("ny-rest");
        start = performance.now();
        fit();
        timer = window.setTimeout(finish, 4500);
    }
    greeting.querySelector(".ny-dismiss").addEventListener("click", dismiss);
    greeting.querySelector(".ny-replay").addEventListener("click", play);
    window.addEventListener("resize", fit, options);
    reduced.addEventListener("change", fit, options);
    window.addEventListener("keydown", event => {
        if (event.key === "Escape" || !controls.contains(event.target))
            dismiss();
    }, options);
    // The scene intercepts clicks until it is fully hidden; never click through to obscured links.
    greeting.querySelector(".ny-scene").addEventListener("click", dismiss);
    window.addEventListener("scroll", dismiss, options);
    document.body.append(greeting);
    play();
})();
