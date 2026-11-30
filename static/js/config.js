// Shared Pakistan defaults and formatting helpers
const PARKSLOT_CONFIG = {
    map: {
        lat: 24.8607,
        lng: 67.0011,
        zoom: 12
    },
    timezone: "Asia/Karachi",
    currency: "PKR",
    phonePrefix: "+92"
};

function formatPricePerHour(price) {
    return `${PARKSLOT_CONFIG.currency} ${price} / hour`;
}

function formatPakistanTime(isoStr) {
    if (!isoStr) return "";
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    return new Intl.DateTimeFormat("en-PK", {
        timeZone: PARKSLOT_CONFIG.timezone,
        dateStyle: "medium",
        timeStyle: "short"
    }).format(dt) + " PKT";
}
