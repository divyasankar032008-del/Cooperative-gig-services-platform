function toggleWorkerFields() {
  const role = document.getElementById("role");
  const fields = document.getElementById("worker-fields");
  if (role && fields) fields.classList.toggle("hidden", role.value !== "worker");
}
document.addEventListener("DOMContentLoaded", toggleWorkerFields);
