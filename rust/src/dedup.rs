//! Deduplicação por data entre arquivos, preservando continuação de página.

use crate::model::Operation;
use std::collections::HashMap;

struct Segment {
    origem: String,
    data: String,
    ops: Vec<Operation>,
    ordem: usize,
}

pub fn deduplicar_operacoes_sobrepostas(operations: &[Operation]) -> Vec<Operation> {
    if operations.is_empty() {
        return Vec::new();
    }
    let mut segments: Vec<Segment> = Vec::new();
    for (index, op) in operations.iter().enumerate() {
        let origem = if !op.origem.is_empty() {
            op.origem.clone()
        } else {
            op.arquivo.clone()
        };
        if let Some(current) = segments.last_mut() {
            if current.origem == origem && current.data == op.data {
                current.ops.push(op.clone());
                continue;
            }
        }
        segments.push(Segment {
            origem,
            data: op.data.clone(),
            ops: vec![op.clone()],
            ordem: index,
        });
    }

    let mut by_date: HashMap<String, Vec<usize>> = HashMap::new();
    for (index, segment) in segments.iter().enumerate() {
        if !segment.data.is_empty() {
            by_date.entry(segment.data.clone()).or_default().push(index);
        }
    }

    let mut winners = std::collections::HashSet::new();
    for indexes in by_date.values() {
        if indexes.len() == 1 {
            winners.insert(indexes[0]);
            continue;
        }
        let mut best = indexes[0];
        for &index in indexes.iter().skip(1) {
            let current = &segments[index];
            let chosen = &segments[best];
            if current.ops.len() > chosen.ops.len()
                || (current.ops.len() == chosen.ops.len() && current.ordem < chosen.ordem)
            {
                best = index;
            }
        }
        winners.insert(best);
    }

    let mut result = Vec::new();
    for (index, segment) in segments.iter().enumerate() {
        if segment.data.is_empty() || winners.contains(&index) {
            result.extend(segment.ops.iter().map(Operation::exportable));
        }
    }
    result
}

pub fn sort_by_date(operations: &mut [Operation]) {
    operations.sort_by(|a, b| {
        parse_date(&a.data)
            .cmp(&parse_date(&b.data))
            .then(a.ticker.cmp(&b.ticker))
    });
}

fn parse_date(value: &str) -> (i32, i32, i32) {
    let parts: Vec<&str> = value.split('/').collect();
    if parts.len() == 3 {
        let day = parts[0].parse().unwrap_or(0);
        let month = parts[1].parse().unwrap_or(0);
        let year = parts[2].parse().unwrap_or(0);
        (year, month, day)
    } else {
        (0, 0, 0)
    }
}

pub fn filter_by_ticker(operations: Vec<Operation>, ticker: Option<&str>) -> Vec<Operation> {
    let Some(target) = ticker.filter(|value| !value.trim().is_empty()) else {
        return operations;
    };
    let wanted = crate::ticker::normalize_ticker(target);
    operations
        .into_iter()
        .filter(|op| crate::ticker::normalize_ticker(&op.ticker) == wanted)
        .collect()
}
