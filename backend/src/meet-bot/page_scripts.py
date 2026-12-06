TOP_RIGHT_CLOSE_JS = """prompt => {
    const visible = element => {
        const rect = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        return rect.width > 0 && rect.height > 0 &&
            style.display !== "none" &&
            style.visibility !== "hidden";
    };

    const cameraButton = [...document.querySelectorAll('button, [role="button"]')]
        .find(button =>
            visible(button) &&
            /use camera/i.test(button.innerText || button.getAttribute("aria-label") || "")
        );
    if (!cameraButton) return {error: "Use camera button not found"};

    let dialog = cameraButton.parentElement;
    while (dialog && !dialog.contains(prompt)) dialog = dialog.parentElement;
    while (dialog && dialog.parentElement) {
        const rect = dialog.getBoundingClientRect();
        if (
            rect.width >= window.innerWidth * 0.6 &&
            rect.height >= window.innerHeight * 0.5
        ) break;
        dialog = dialog.parentElement;
    }
    if (!dialog) return {error: "Camera prompt container not found"};

    const dialogRect = dialog.getBoundingClientRect();
    const candidates = [...dialog.querySelectorAll(
        'button, [role="button"], [aria-label], [title], [tabindex], svg'
    )].filter(element => {
        if (!visible(element)) return false;
        const rect = element.getBoundingClientRect();
        const x = rect.left + rect.width / 2;
        const y = rect.top + rect.height / 2;
        const style = getComputedStyle(element);
        return x > dialogRect.left + dialogRect.width * 0.78 &&
            y < dialogRect.top + dialogRect.height * 0.24 &&
            rect.width < dialogRect.width * 0.22 &&
            rect.height < dialogRect.height * 0.22 &&
            (style.cursor === "pointer" ||
             element.matches('button, [role="button"], [aria-label], [title], [tabindex]'));
    }).sort((a, b) => {
        const ar = a.getBoundingClientRect();
        const br = b.getBoundingClientRect();
        return ar.width * ar.height - br.width * br.height;
    });

    const target = candidates[0];
    if (target) {
        (target.closest('button, [role="button"]') || target).click();
        return {clicked: "top-right control"};
    }

    const x = dialogRect.right - Math.min(24, dialogRect.width * 0.04);
    const y = dialogRect.top + Math.min(24, dialogRect.height * 0.06);
    const hit = document.elementFromPoint(x, y);
    if (!hit || !dialog.contains(hit)) {
        return {error: "No close control in prompt's top-right"};
    }
    hit.click();
    return {clicked: "top-right hit target"};
}"""

CAPTIONS_JS = """() => {
    const region = document.querySelector('[role="region"][aria-label*="aption" i]');
    if (!region) return null;

    const parse = block => {
        const lines = (block.innerText || "")
            .split("\\n").map(s => s.trim()).filter(Boolean);
        if (lines.length < 2) return null;
        return {speaker: lines[0], text: lines.slice(1).join(" ")};
    };

    const out = [];
    const seen = new Set();

    region.querySelectorAll("img").forEach(img => {
        const row = img.parentElement;
        const block = row && row.parentElement;
        if (!block || block === region || seen.has(block)) return;
        if (!region.contains(block)) return;
        seen.add(block);
        const item = parse(block);
        if (item) out.push(item);
    });

    if (!out.length) {
        region.querySelectorAll(".nMcdL").forEach(block => {
            const item = parse(block);
            if (item) out.push(item);
        });
    }

    return out;
}"""
