"use strict";

let lastResult = null;

function toArray(value) {
    if (Array.isArray(value)) return value;
    return value ? [value] : [];
}

function setList(elementId, values, emptyMessage) {
    const element = document.getElementById(elementId);
    element.innerText = values.length > 0 ? values.join("\n") : emptyMessage;
}

function setCount(elementId, value, fallback) {
    document.getElementById(elementId).innerText = value ?? fallback;
}

function showStatus(message, isError = false) {
    const status = document.getElementById("statusMessage");
    status.innerText = message;
    status.classList.toggle("error", isError);
}

document.getElementById("processBtn").addEventListener("click", async () => {
    const button = document.getElementById("processBtn");
    const file = document.getElementById("csvFile").files[0];

    if (!file) {
        showStatus("Please choose a CSV file first.", true);
        return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
        showStatus("Only CSV files are allowed.", true);
        return;
    }
    if (file.size > 2 * 1024 * 1024) {
        showStatus("The CSV file cannot exceed 2 MB.", true);
        return;
    }

    button.disabled = true;
    button.innerText = "Processing...";
    showStatus("Processing IOC indicators...");

    try {
        const csvText = await file.text();
        const response = await fetch("/api/process", {
            method: "POST",
            headers: { "Content-Type": "text/plain; charset=utf-8" },
            body: csvText
        });

        let data;
        try {
            data = await response.json();
        } catch {
            throw new Error("The server returned an invalid response.");
        }

        if (!response.ok || data.Error || data.error) {
            throw new Error(data.Error || data.error || `HTTP ${response.status}`);
        }

        const urls = toArray(data.Urls);
        const domains = toArray(data.Domains);
        const emails = toArray(data.Emails);
        const ips = toArray(data.Ips);
        const sha256 = toArray(data.Sha256);
        const sha1 = toArray(data.Sha1);

        lastResult = {
            urls, domains, emails, ips, sha256, sha1,
            domainQuery: data.DomainQuery || "",
            ipQuery: data.IpQuery || ""
        };

        setList("domains", domains, "No domains");
        setList("emails", emails, "No email indicators");
        setList("urls", urls, "No URLs");
        setList("ips", ips, "No IP addresses");
        setList("sha256", sha256, "No SHA256 values");
        setList("sha1", sha1, "No SHA1 values");

        document.getElementById("domainQueryBox").value = lastResult.domainQuery;
        document.getElementById("ipQueryBox").value = lastResult.ipQuery;

        setCount("urlCount", data.UrlCount, urls.length);
        setCount("domainCount", data.DomainCount, domains.length);
        setCount("emailCount", data.EmailCount, emails.length);
        setCount("ipCount", data.IpCount, ips.length);
        setCount("sha256Count", data.Sha256Count, sha256.length);
        setCount("sha1Count", data.Sha1Count, sha1.length);

        showStatus("CSV processed successfully.");
    } catch (error) {
        showStatus(`Processing failed: ${error.message}`, true);
    } finally {
        button.disabled = false;
        button.innerText = "Process CSV";
    }
});

document.querySelectorAll("[data-copy]").forEach(button => {
    button.addEventListener("click", async () => {
        const target = document.getElementById(button.dataset.copy);
        if (!target) return;

        const value = target.tagName === "TEXTAREA" ? target.value : target.innerText;
        if (!value || value.startsWith("Waiting for CSV") || value.startsWith("No ")) {
            showStatus("There is nothing to copy.", true);
            return;
        }

        try {
            await navigator.clipboard.writeText(value);
            const original = button.innerText;
            button.innerText = "Copied";
            setTimeout(() => { button.innerText = original; }, 1200);
        } catch {
            showStatus("Clipboard access was blocked by the browser.", true);
        }
    });
});

document.getElementById("exportBtn").addEventListener("click", () => {
    if (!lastResult) {
        showStatus("Process a CSV file before exporting.", true);
        return;
    }

    const sections = [
        ["URLS", lastResult.urls],
        ["DOMAINS", lastResult.domains],
        ["EMAILS", lastResult.emails],
        ["IP", lastResult.ips],
        ["SHA256", lastResult.sha256],
        ["SHA1", lastResult.sha1],
        ["ELASTIC DOMAIN + URL QUERY", [lastResult.domainQuery]],
        ["ELASTIC IP QUERY", [lastResult.ipQuery]]
    ];

    const output = sections.map(([title, values]) =>
        `${title}:\r\n${values.filter(Boolean).join("\r\n")}`
    ).join("\r\n\r\n");

    const blob = new Blob([output], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "IOC_Output.txt";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
});
