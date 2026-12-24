import { Box, FormControlLabel, MenuItem, Slider, Switch, TextField, Typography } from "@mui/material"
import { palette } from "../../pages/setup_das/SetupDasStyled"
import { parseNumber } from "./configFormUtils"

// Every field reads values[name] and reports changes with onChange(name, value).

export function ConfigTextField({ name, values, onChange, ...props }) {
  return (
    <TextField
      fullWidth
      required
      size="small"
      value={values[name] ?? ""}
      onChange={({ target }) =>
        onChange(name, props.type === "number" ? parseNumber(target.value) : target.value)
      }
      {...props}
    />
  )
}

// options: { value: label }
export function ConfigSelect({ options, ...props }) {
  return (
    <ConfigTextField select required={false} {...props}>
      {Object.entries(options).map(([value, label]) => (
        <MenuItem key={value} value={value}>{label}</MenuItem>
      ))}
    </ConfigTextField>
  )
}

// control: Switch or Checkbox
export function ConfigSwitch({ name, values, onChange, label, control = Switch, size }) {
  const Control = control

  return (
    <FormControlLabel
      label={label}
      control={
        <Control
          size={size}
          checked={Boolean(values[name])}
          onChange={({ target }) => onChange(name, target.checked)}
        />
      }
    />
  )
}

export function ConfigSlider({ name, values, onChange, label }) {
  const value = Number(values[name]) || 0

  return (
    <Box sx={{ gridColumn: "1 / -1", maxWidth: "50%" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 1, mb: 0.5 }}>
        <Typography sx={{ fontSize: 13, color: palette.textSecondary, minWidth: 0 }}>
          {label}
        </Typography>
        <Typography
          sx={{
            fontSize: 13,
            fontWeight: 600,
            color: palette.textPrimary,
            flexShrink: 0,
            fontVariantNumeric: "tabular-nums"
          }}
        >
          {value.toFixed(1)}
        </Typography>
      </Box>
      <Slider
        size="small"
        value={value}
        min={0}
        max={1}
        step={0.1}
        valueLabelDisplay="auto"
        onChange={(_, next) => onChange(name, next)}
        sx={{ color: palette.accent, "& .MuiSlider-rail": { opacity: 0.35 } }}
      />
    </Box>
  )
}
