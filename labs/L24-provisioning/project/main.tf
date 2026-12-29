terraform {
  required_version = ">= 1.10"
}

variable "web_count" {
  type    = number
  default = 2
}

locals {
  machines = merge(
    { for i in range(var.web_count) : "gateway-${i + 1}" => { address = "web${i + 1}", role = "gateway" } },
    { "database-1" = { address = "db1", role = "database" } },
  )
}

# Stands for a virtual machine of your provider.
resource "terraform_data" "machine" {
  for_each = local.machines
  input    = each.value
}

output "machines" {
  description = "Everything that Ansible needs, and nothing else."
  value       = { for name, machine in terraform_data.machine : name => machine.output }
}
